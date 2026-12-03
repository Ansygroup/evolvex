import uuid
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import Engine, text

from apps.api import create_app
from core.config import Settings

BODY = {"requested_by": "director"}


def _client(scratch_url: str, eager: bool) -> Iterator[TestClient]:
    settings = Settings(
        _env_file=None, database_url=SecretStr(scratch_url), redis_url=None, worker_eager=eager
    )
    app = create_app(settings)
    with TestClient(app) as test_client:
        yield test_client
    app.state.db_engine.dispose()


@pytest.fixture
def eager(migrated: Engine, scratch_url: str) -> Iterator[TestClient]:
    yield from _client(scratch_url, True)


@pytest.fixture
def no_worker(migrated: Engine, scratch_url: str) -> Iterator[TestClient]:
    yield from _client(scratch_url, False)


def _actions(engine: Engine, subject: str) -> list[str]:
    with engine.connect() as connection:
        rows = connection.execute(
            text("SELECT action FROM audit_log WHERE subject_id = :s ORDER BY id"), {"s": subject}
        )
        return [row[0] for row in rows]


def test_cycle_runs_through_the_eager_worker(eager: TestClient, migrated: Engine) -> None:
    response = eager.post("/evolution/cycle", json=BODY)
    assert response.status_code == 202
    body = response.json()
    assert (body["worker"], body["engine"]) == ("queued", "not_built")
    cycle = body["cycle"]
    assert (cycle["status"], cycle["iterations_used"]) == ("done", 1)
    assert cycle["result"] == {"engine": "not_built", "iterations": 1, "research_tasks_queued": 0}
    assert _actions(migrated, cycle["id"]) == [
        "evolution_cycle.queued",
        "evolution_cycle.running",
        "evolution_cycle.done",
    ]
    history = eager.get("/evolution/history", params={"status": "done"}).json()
    assert history["total"] == 1 and history["items"][0]["id"] == cycle["id"]


def test_one_active_cycle_and_cancel(no_worker: TestClient, migrated: Engine) -> None:
    first = no_worker.post("/evolution/cycle", json=BODY).json()
    assert (first["worker"], first["cycle"]["status"]) == ("not_configured", "queued")
    assert no_worker.post("/evolution/cycle", json=BODY).status_code == 409
    cancel = f"/evolution/cycle/{first['cycle']['id']}/cancel"
    assert no_worker.post(cancel, json=BODY).json()["status"] == "cancelled"
    assert no_worker.post(cancel, json=BODY).status_code == 409
    missing = no_worker.post(f"/evolution/cycle/{uuid.uuid4()}/cancel", json=BODY)
    assert missing.status_code == 404
    assert no_worker.post("/evolution/cycle", json=BODY).status_code == 202
    assert no_worker.get("/evolution/history").json()["total"] == 2
