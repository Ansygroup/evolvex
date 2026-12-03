import uuid
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import Engine, text

from apps.api import create_app
from core.config import Settings
from core.planning.schemas import MAX_DEPTH, MAX_QUEUED_TASKS

SHA = "a" * 64


@pytest.fixture
def client(migrated: Engine, scratch_url: str) -> Iterator[TestClient]:
    settings = Settings(_env_file=None, database_url=SecretStr(scratch_url), redis_url=None)
    app = create_app(settings)
    with TestClient(app) as test_client:
        yield test_client
    app.state.db_engine.dispose()


def _audit(engine: Engine) -> list[dict[str, Any]]:
    with engine.connect() as connection:
        rows = connection.execute(
            text("SELECT actor, action, subject_type, subject_id FROM audit_log ORDER BY id")
        )
        return [dict(row._mapping) for row in rows]


def _source(client: TestClient, **fields: Any) -> dict[str, Any]:
    body = {"kind": "book", "title": "Motion Design", "requested_by": "tester"} | fields
    response = client.post("/sources/ingest", json=body)
    assert response.status_code == 201, response.text
    result: dict[str, Any] = response.json()
    return result


def test_ingest_registers_metadata_unreviewed_and_audits(
    client: TestClient, migrated: Engine, scratch_url: str
) -> None:
    source = _source(client, author="A. Author", content_sha256=SHA, usage_rights="CC BY 4.0")
    assert source["license_status"] == "unreviewed"
    assert source["verified"] is False
    assert _audit(migrated) == [
        {
            "actor": "tester",
            "action": "source.ingested",
            "subject_type": "source",
            "subject_id": source["id"],
        }
    ]
    duplicate = client.post(
        "/sources/ingest",
        json={"kind": "book", "title": "Copy", "content_sha256": SHA, "requested_by": "t"},
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["detail"]["existing_id"] == source["id"]
    claimed = client.post(
        "/sources/ingest",
        json={"kind": "web", "title": "x", "requested_by": "t", "license_status": "reviewed"},
    )
    assert claimed.status_code == 422
    assert len(_audit(migrated)) == 1
    assert scratch_url not in duplicate.text + claimed.text


def test_source_search_filters_and_paginates(client: TestClient) -> None:
    _source(client, title="Three.js Journey", author="Bruno")
    _source(client, kind="paper", title="Real-time Rendering 100%")
    _source(client, kind="official_docs", title="WebGL Fundamentals", author="Bruno")
    by_author = client.get("/sources/search", params={"q": "bruno"}).json()
    assert by_author["total"] == 2
    assert client.get("/sources/search", params={"kind": "paper"}).json()["total"] == 1
    assert client.get("/sources/search", params={"q": "100%"}).json()["total"] == 1
    assert client.get("/sources/search", params={"q": "%"}).json()["total"] == 1
    page = client.get("/sources/search", params={"limit": 2, "offset": 2}).json()
    assert (page["total"], len(page["items"]), page["limit"], page["offset"]) == (3, 1, 2, 2)
    assert client.get("/sources/search", params={"limit": 0}).status_code == 422


def test_research_start_queues_only_and_guards_loops(client: TestClient, migrated: Engine) -> None:
    started = client.post("/research/start", json={"goal": "WebGL", "requested_by": "director"})
    assert started.status_code == 201
    body = started.json()
    assert body["engine"] == "not_built"
    assert (body["task"]["status"], body["task"]["depth"], body["task"]["level"]) == (
        "queued",
        0,
        "discovery",
    )
    assert _audit(migrated)[-1]["action"] == "research_task.queued"
    parent = body["task"]["id"]
    for depth in range(1, MAX_DEPTH + 1):
        child = client.post(
            "/research/start",
            json={"goal": "deeper", "requested_by": "d", "parent_id": parent, "level": "gap"},
        )
        assert child.json()["task"]["depth"] == depth
        parent = child.json()["task"]["id"]
    too_deep = client.post(
        "/research/start", json={"goal": "deeper", "requested_by": "d", "parent_id": parent}
    )
    assert too_deep.status_code == 422
    missing = client.post(
        "/research/start",
        json={"goal": "x" * 3, "requested_by": "d", "parent_id": str(uuid.uuid4())},
    )
    assert missing.status_code == 404
    over_budget = client.post(
        "/research/start",
        json={"goal": "big", "requested_by": "d", "budget": {"max_minutes": 10_000}},
    )
    assert over_budget.status_code == 422
    listed = client.get("/research/tasks", params={"level": "gap"}).json()
    assert listed["total"] == MAX_DEPTH
    assert len(_audit(migrated)) == MAX_DEPTH + 1


def test_research_queue_has_a_hard_limit(client: TestClient, migrated: Engine) -> None:
    with migrated.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO research_tasks (goal, level, requested_by) "
                "SELECT 'filler', 'discovery', 'seed' FROM generate_series(1, :n)"
            ),
            {"n": MAX_QUEUED_TASKS},
        )
    refused = client.post("/research/start", json={"goal": "one more", "requested_by": "d"})
    assert refused.status_code == 409


def _versions(engine: Engine, skill_id: str, versions: list[tuple[str, str]]) -> None:
    with engine.begin() as connection:
        skill: uuid.UUID = connection.execute(
            text(
                "INSERT INTO skills (skill_id, name, domain) "
                "VALUES (:s, :s, 'motion-design') RETURNING id"
            ),
            {"s": skill_id},
        ).scalar_one()
        for version, status in versions:
            connection.execute(
                text("INSERT INTO skill_versions (skill_id, version, status) VALUES (:k, :v, :st)"),
                {"k": skill, "v": version, "st": status},
            )


def test_skills_are_read_only_and_report_active_or_latest(
    client: TestClient, migrated: Engine
) -> None:
    _versions(
        migrated,
        "motion.parallax-scrolling",
        [("1.0.0", "active"), ("1.10.0", "candidate"), ("1.2.0", "testing")],
    )
    _versions(migrated, "motion.camera-orbit", [("0.1.0", "discovered")])
    detail = client.get("/skills/motion.parallax-scrolling").json()
    assert detail["current_reason"] == "active"
    assert detail["current"]["version"] == "1.0.0"
    assert detail["current"]["provenance"] == {"verified": False, "license_status": "unreviewed"}
    assert detail["current"]["quality"] == {"score": 0, "last_evaluated_at": None}
    assert [v["version"] for v in detail["versions"]] == ["1.10.0", "1.2.0", "1.0.0"]
    latest = client.get("/skills/motion.camera-orbit").json()
    assert (latest["current_reason"], latest["current"]["status"]) == ("latest", "discovered")
    assert client.get("/skills/motion.unknown").status_code == 404
    assert client.get("/skills/Not A Skill").status_code == 422
    active_only = client.get("/skills/search", params={"status": "active"}).json()
    assert [s["skill_id"] for s in active_only["items"]] == ["motion.parallax-scrolling"]
    assert active_only["items"][0]["latest_version"] == "1.10.0"
    assert client.get("/skills/search", params={"q": "orbit"}).json()["total"] == 1
    assert client.post("/skills/motion.camera-orbit", json={"status": "active"}).status_code == 405
    assert _audit(migrated) == []
