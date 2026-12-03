import uuid
from collections.abc import Callable, Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import Engine, text

from apps.api import create_app
from core.config import Settings
from core.policy_engine import Gate, GateStatus, gates

SKILL = "motion.parallax-scrolling"


@pytest.fixture
def client(migrated: Engine, scratch_url: str) -> Iterator[TestClient]:
    settings = Settings(_env_file=None, database_url=SecretStr(scratch_url), redis_url=None)
    app = create_app(settings)
    with TestClient(app) as test_client:
        yield test_client
    app.state.db_engine.dispose()


def _staging(engine: Engine, add: Callable[..., uuid.UUID]) -> uuid.UUID:
    with engine.begin() as connection:
        skill: uuid.UUID = connection.execute(
            text(
                "INSERT INTO skills (skill_id, name, domain) "
                "VALUES (:s, 'Parallax', 'motion-design') RETURNING id"
            ),
            {"s": SKILL},
        ).scalar_one()
        return add(connection, skill, "1.0.0", "staging")


def _status(engine: Engine, version: uuid.UUID) -> str:
    with engine.connect() as connection:
        status: str = connection.execute(
            text("SELECT status FROM skill_versions WHERE id = :i"), {"i": version}
        ).scalar_one()
        return status


def _actions(engine: Engine) -> list[str]:
    with engine.connect() as connection:
        return list(connection.execute(text("SELECT action FROM audit_log ORDER BY id")).scalars())


def _request(client: TestClient, **fields: Any) -> Any:
    body = {"requested_by": "evolution_manager", "requested_by_kind": "agent"} | fields
    return client.post(f"/skills/{SKILL}/promote", json=body)


def _decide(client: TestClient, approval: str, **fields: Any) -> Any:
    body = {"decision": "approved", "decided_by": "ansy", "actor_kind": "human"} | fields
    return client.post(f"/approvals/{approval}/decide", json=body)


def test_promote_only_creates_a_request_and_gates_refuse(
    client: TestClient, migrated: Engine, add_skill_version: Callable[..., uuid.UUID]
) -> None:
    version = _staging(migrated, add_skill_version)
    response = _request(client)
    assert response.status_code == 202, response.text
    approval = response.json()
    assert (approval["status"], approval["kind"]) == ("pending", "promotion")
    assert _status(migrated, version) == "staging"
    assert _request(client).status_code == 409
    decided = _decide(client, approval["id"])
    assert decided.status_code == 200, decided.text
    promotion = decided.json()["promotion"]
    assert promotion["applied"] is False
    assert "security_review: security review is not built yet" in promotion["reason"]
    assert _status(migrated, version) == "staging"
    assert _actions(migrated) == ["promotion.requested", "approval.approved", "promotion.refused"]
    listed = client.get("/approvals", params={"status": "approved"}).json()
    assert [item["id"] for item in listed["items"]] == [approval["id"]]


def test_agents_cannot_decide_or_request_without_policy(
    client: TestClient, migrated: Engine, add_skill_version: Callable[..., uuid.UUID]
) -> None:
    _staging(migrated, add_skill_version)
    assert _request(client, requested_by="skill_builder").status_code == 403
    assert _request(client, requested_by_kind="approval_system").status_code == 422
    approval = _request(client).json()["id"]
    assert _decide(client, approval, actor_kind="agent", decided_by="x").status_code == 403
    assert _decide(client, approval, actor_kind="approval_system").status_code == 403
    assert _decide(client, approval, decided_by="quality_guardian").status_code == 403
    human_request = _request(
        client, version="1.0.0", requested_by="ansy", requested_by_kind="human"
    )
    assert human_request.status_code == 409
    assert _decide(client, approval, decision="rejected").status_code == 200
    assert _decide(client, approval).status_code == 409
    assert _decide(client, str(uuid.uuid4())).status_code == 404


def test_nobody_decides_their_own_request(
    client: TestClient, migrated: Engine, add_skill_version: Callable[..., uuid.UUID]
) -> None:
    _staging(migrated, add_skill_version)
    approval = _request(client, requested_by="ansy", requested_by_kind="human").json()["id"]
    assert _decide(client, approval).status_code == 403
    assert _decide(client, approval, decided_by="reviewer").status_code == 200


def test_activation_happens_only_when_every_gate_passes(
    client: TestClient,
    migrated: Engine,
    add_skill_version: Callable[..., uuid.UUID],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    version = _staging(migrated, add_skill_version)
    approval = _request(client).json()["id"]
    monkeypatch.setattr(
        gates, "promotion_gates", lambda session, version_id: [Gate("x", GateStatus.PASSED, "ok")]
    )
    result = _decide(client, approval).json()
    assert result["promotion"]["applied"] is True
    assert _status(migrated, version) == "active"
    assert result["approval"]["consumed_at"] is not None
    assert _actions(migrated)[-1] == "skill.activated"
