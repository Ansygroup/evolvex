import json
import uuid
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from apps.api import create_app
from core.config import Settings
from core.policy_engine import GateStatus, gates
from evaluation.benchmarks import cases

SKILL = "text.slugify"
BENCH = "text.slugify.core"


@pytest.fixture
def client(migrated: Engine, scratch_url: str) -> Iterator[TestClient]:
    settings = Settings(_env_file=None, database_url=SecretStr(scratch_url), redis_url=None)
    app = create_app(settings)
    with TestClient(app) as test_client:
        yield test_client
    app.state.db_engine.dispose()


def _seed(engine: Engine) -> dict[str, uuid.UUID]:
    ids: dict[str, uuid.UUID] = {}
    with engine.begin() as connection:
        skill: uuid.UUID = connection.execute(
            text(
                "INSERT INTO skills (skill_id, name, domain) "
                "VALUES (:s, 'Slugify', 'text') RETURNING id"
            ),
            {"s": SKILL},
        ).scalar_one()
        for version in ("0.1.0", "0.2.0", "0.3.0", "0.9.0"):
            asset = (
                [] if version == "0.9.0" else [{"kind": "builtin", "entry": f"{SKILL}@{version}"}]
            )
            ids[version] = connection.execute(
                text(
                    "INSERT INTO skill_versions (skill_id, version, status, assets) "
                    "VALUES (:s, :v, 'candidate', CAST(:a AS jsonb)) RETURNING id"
                ),
                {"s": skill, "v": version, "a": json.dumps(asset)},
            ).scalar_one()
    return ids


def _test(client: TestClient, version: str, **fields: Any) -> Any:
    body = {
        "version": version,
        "benchmark_key": BENCH,
        "requested_by": "experimenter",
        "requested_by_kind": "agent",
    } | fields
    return client.post(f"/skills/{SKILL}/test", json=body)


def test_first_real_number_against_the_fixed_baseline(client: TestClient, migrated: Engine) -> None:
    ids = _seed(migrated)
    before = _test(client, "0.2.0")
    assert before.status_code == 200
    assert before.json()["comparison"] == "no_baseline"

    fixed = _test(client, "0.1.0", baseline=True, requested_by="ansy", requested_by_kind="human")
    assert fixed.status_code == 200, fixed.text
    base = fixed.json()["run"]
    assert (base["passed"], base["total"]) == (7, 14)

    run = _test(client, "0.2.0")
    assert run.status_code == 200
    body = run.json()
    print(
        f"\nFIRST NUMBER: {SKILL} 0.2.0 {body['run']['passed']}/{body['run']['total']} "
        f"vs fixed baseline 0.1.0 {body['baseline']['passed']}/{body['baseline']['total']}: "
        f"{body['comparison']}"
    )
    assert (body["run"]["passed"], body["run"]["total"]) == (14, 14)
    assert body["baseline"]["version"] == "0.1.0"
    assert body["comparison"] == "beats"
    assert body["failed_cases"] == []

    with Session(migrated) as session:
        assert gates.benchmark_gate(session, ids["0.2.0"]).status is GateStatus.PASSED
        assert gates.benchmark_gate(session, ids["0.9.0"]).status is GateStatus.FAILED
    with migrated.connect() as connection:
        statuses: set[str] = set(
            connection.execute(text("SELECT status FROM skill_versions")).scalars()
        )
        actions: list[str] = list(
            connection.execute(text("SELECT action FROM audit_log ORDER BY id")).scalars()
        )
        stored: int = connection.execute(
            text("SELECT count(*) FROM benchmark_runs WHERE is_baseline")
        ).scalar_one()
    assert statuses == {"candidate"}
    assert actions == ["benchmark.run", "benchmark.baseline", "benchmark.run"]
    assert stored == 1


def test_baseline_is_fixed_and_human_only(client: TestClient, migrated: Engine) -> None:
    _seed(migrated)
    agent = _test(client, "0.1.0", baseline=True)
    assert agent.status_code == 403
    human = {"requested_by": "ansy", "requested_by_kind": "human"}
    assert _test(client, "0.1.0", baseline=True, **human).status_code == 200
    again = _test(client, "0.2.0", baseline=True, **human)
    assert again.status_code == 409


def test_refusals(client: TestClient, migrated: Engine) -> None:
    _seed(migrated)
    assert _test(client, "0.2.0", requested_by="evolution_manager").status_code == 403
    assert _test(client, "0.9.0").status_code == 422
    assert _test(client, "9.9.9").status_code == 404
    assert _test(client, "0.2.0", benchmark_key="nothing.here").status_code == 404
    assert (
        client.post(
            "/skills/motion.parallax-scrolling/test",
            json={
                "version": "1.0.0",
                "benchmark_key": BENCH,
                "requested_by": "experimenter",
                "requested_by_kind": "agent",
            },
        ).status_code
        == 409
    )
    with migrated.connect() as connection:
        runs: int = connection.execute(text("SELECT count(*) FROM benchmark_runs")).scalar_one()
        logged: int = connection.execute(text("SELECT count(*) FROM audit_log")).scalar_one()
    assert runs == 0
    assert logged == 0


def test_heldout_has_its_own_fixed_baseline(client: TestClient, migrated: Engine) -> None:
    ids = _seed(migrated)
    human = {"requested_by": "ansy", "requested_by_kind": "human"}
    held = {"benchmark_key": "text.slugify.heldout"}
    assert _test(client, "0.1.0", baseline=True, **human).status_code == 200
    fixed = _test(client, "0.1.0", baseline=True, **held, **human)
    assert fixed.status_code == 200, fixed.text
    assert (fixed.json()["run"]["passed"], fixed.json()["run"]["total"]) == (8, 34)
    assert _test(client, "0.2.0", baseline=True, **held, **human).status_code == 409

    run = _test(client, "0.2.0", **held)
    assert run.status_code == 200
    body = run.json()
    print(
        f"\nHELD-OUT NUMBER: {SKILL} 0.2.0 {body['run']['passed']}/{body['run']['total']} "
        f"vs fixed baseline 0.1.0 {body['baseline']['passed']}/{body['baseline']['total']}: "
        f"{body['comparison']}; failed: {', '.join(body['failed_cases'])}"
    )
    assert (body["run"]["passed"], body["run"]["total"]) == (33, 34)
    assert body["comparison"] == "beats"
    assert body["failed_cases"] == ["mixed-separators"]
    assert body["case_set_sha256"] == cases.PINNED["text.slugify.heldout"]

    with Session(migrated) as session:
        assert gates.benchmark_gate(session, ids["0.2.0"]).status is GateStatus.PASSED
    with migrated.connect() as connection:
        benchmarks: int = connection.execute(text("SELECT count(*) FROM benchmarks")).scalar_one()
        baselines: int = connection.execute(
            text("SELECT count(*) FROM benchmark_runs WHERE is_baseline")
        ).scalar_one()
    assert (benchmarks, baselines) == (2, 2)


def test_fresh_set_has_its_own_fixed_baseline(client: TestClient, migrated: Engine) -> None:
    _seed(migrated)
    human = {"requested_by": "ansy", "requested_by_kind": "human"}
    fresh = {"benchmark_key": "text.slugify.fresh"}
    fixed = _test(client, "0.1.0", baseline=True, **fresh, **human)
    assert fixed.status_code == 200, fixed.text
    assert (fixed.json()["run"]["passed"], fixed.json()["run"]["total"]) == (1, 20)
    assert _test(client, "0.2.0", baseline=True, **fresh, **human).status_code == 409

    body = _test(client, "0.2.0", **fresh).json()
    print(
        f"\nFRESH NUMBER: {SKILL} 0.2.0 {body['run']['passed']}/{body['run']['total']} "
        f"vs fixed baseline 0.1.0 {body['baseline']['passed']}/{body['baseline']['total']}: "
        f"{body['comparison']}; failed: {', '.join(body['failed_cases'])}"
    )
    assert (body["run"]["passed"], body["run"]["total"]) == (19, 20)
    assert body["comparison"] == "beats"
    assert body["failed_cases"] == ["dunder-file"]
    assert body["case_set_sha256"] == cases.PINNED["text.slugify.fresh"]


def test_030_against_each_fixed_baseline(client: TestClient, migrated: Engine) -> None:
    ids = _seed(migrated)
    human = {"requested_by": "ansy", "requested_by_kind": "human"}
    expected = {
        "text.slugify.core": (14, 14),
        "text.slugify.heldout": (34, 34),
        "text.slugify.fresh": (20, 20),
    }
    for key, score in expected.items():
        fixed = _test(client, "0.1.0", baseline=True, benchmark_key=key, **human)
        assert fixed.status_code == 200, fixed.text
        body = _test(client, "0.3.0", benchmark_key=key).json()
        print(
            f"\n0.3.0 NUMBER: {key} {body['run']['passed']}/{body['run']['total']} "
            f"vs fixed baseline 0.1.0 {body['baseline']['passed']}/{body['baseline']['total']}: "
            f"{body['comparison']}"
        )
        assert (body["run"]["passed"], body["run"]["total"]) == score
        assert body["comparison"] == "beats"
        assert body["failed_cases"] == []
    with Session(migrated) as session:
        assert gates.benchmark_gate(session, ids["0.3.0"]).status is GateStatus.PASSED
    with migrated.connect() as connection:
        statuses: set[str] = set(
            connection.execute(text("SELECT status FROM skill_versions")).scalars()
        )
    assert statuses == {"candidate"}
