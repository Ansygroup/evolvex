import uuid
from collections.abc import Callable

import pytest
from sqlalchemy import Connection, Engine, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from core.policy_engine import GateStatus, all_passed, promotion_gates

AddVersion = Callable[..., uuid.UUID]


def _skill(connection: Connection) -> uuid.UUID:
    skill: uuid.UUID = connection.execute(
        text(
            "INSERT INTO skills (skill_id, name, domain) "
            "VALUES ('motion.parallax-scrolling', 'Parallax', 'motion-design') RETURNING id"
        )
    ).scalar_one()
    return skill


def _approval(connection: Connection, version: uuid.UUID, decided: bool = True) -> uuid.UUID:
    decision = (
        "'approved', 'reviewer', 'human', now()" if decided else "'pending', NULL, NULL, NULL"
    )
    approval: uuid.UUID = connection.execute(
        text(
            "INSERT INTO approvals (kind, subject_type, subject_id, requested_by, "
            "requested_by_kind, status, decided_by, decided_by_kind, decided_at) "
            f"VALUES ('promotion', 'skill_version', :i, 'evolution_manager', 'agent', {decision}) "
            "RETURNING id"
        ),
        {"i": str(version)},
    ).scalar_one()
    return approval


def _set_status(engine: Engine, version: uuid.UUID, status: str) -> None:
    with engine.begin() as connection:
        connection.execute(
            text("UPDATE skill_versions SET status = :s WHERE id = :i"), {"s": status, "i": version}
        )


def _staging(engine: Engine, add: AddVersion, version: str = "1.0.0") -> uuid.UUID:
    with engine.begin() as connection:
        skill = connection.execute(
            text("SELECT id FROM skills WHERE skill_id = 'motion.parallax-scrolling'")
        ).scalar_one_or_none() or _skill(connection)
        return add(connection, skill, version, "staging")


def test_direct_database_activation_needs_a_human_approved_promotion(
    migrated: Engine, add_skill_version: AddVersion
) -> None:
    version = _staging(migrated, add_skill_version)
    with pytest.raises(DBAPIError):
        _set_status(migrated, version, "active")
    with migrated.begin() as connection:
        _approval(connection, version, decided=False)
    with pytest.raises(DBAPIError):
        _set_status(migrated, version, "active")
    with migrated.begin() as connection:
        approval = _approval(connection, version)
    _set_status(migrated, version, "active")
    with migrated.connect() as connection:
        used: object = connection.execute(
            text("SELECT consumed_at FROM approvals WHERE id = :a"), {"a": approval}
        ).scalar_one()
    assert used is not None


def test_a_promotion_approval_is_single_use(
    migrated: Engine, add_skill_version: AddVersion
) -> None:
    version = _staging(migrated, add_skill_version)
    with migrated.begin() as connection:
        approval = _approval(connection, version)
    for status in ("active", "quarantined", "testing", "staging"):
        _set_status(migrated, version, status)
    with pytest.raises(DBAPIError):
        _set_status(migrated, version, "active")
    with migrated.begin() as connection, pytest.raises(DBAPIError):
        connection.execute(
            text("UPDATE approvals SET consumed_at = NULL WHERE id = :a"), {"a": approval}
        )


def test_transitions_cannot_be_skipped_in_the_database(
    migrated: Engine, add_skill_version: AddVersion
) -> None:
    with migrated.begin() as connection:
        skill = _skill(connection)
        candidate = add_skill_version(connection, skill, "1.0.0", "candidate")
    with migrated.begin() as connection:
        _approval(connection, candidate)
    for status in ("active", "staging", "deprecated"):
        with pytest.raises(DBAPIError):
            _set_status(migrated, candidate, status)
    for status in ("staging", "active", "testing"):
        with migrated.begin() as connection, pytest.raises(DBAPIError):
            connection.execute(
                text(
                    "INSERT INTO skill_versions (skill_id, version, status) "
                    "VALUES (:s, '2.0.0', :st)"
                ),
                {"s": skill, "st": status},
            )


def test_agents_cannot_decide_and_decisions_cannot_be_rewritten(migrated: Engine) -> None:
    with migrated.begin() as connection, pytest.raises(DBAPIError):
        connection.execute(
            text(
                "INSERT INTO approvals (kind, subject_type, subject_id, requested_by, "
                "requested_by_kind, status, decided_by, decided_by_kind, decided_at) VALUES "
                "('purchase', 'book', 'b1', 'director', 'agent', 'approved', "
                "'quality_guardian', 'agent', now())"
            )
        )
    with migrated.begin() as connection:
        approval: uuid.UUID = connection.execute(
            text(
                "INSERT INTO approvals (kind, subject_type, subject_id, requested_by, "
                "requested_by_kind, status, decided_by, decided_by_kind, decided_at) VALUES "
                "('external_publish', 'skill', 's1', 'director', 'agent', 'rejected', "
                "'ansy', 'human', now()) RETURNING id"
            )
        ).scalar_one()
    for sql in (
        "UPDATE approvals SET status = 'approved' WHERE id = :a",
        "UPDATE approvals SET subject_id = 's2' WHERE id = :a",
        "DELETE FROM approvals WHERE id = :a",
    ):
        with migrated.begin() as connection, pytest.raises(DBAPIError):
            connection.execute(text(sql), {"a": approval})


def test_promotion_gates_refuse_until_security_review_exists(
    migrated: Engine, add_skill_version: AddVersion
) -> None:
    version = _staging(migrated, add_skill_version)
    weaker = _staging(migrated, add_skill_version, "1.1.0")
    with migrated.begin() as connection:
        benchmark: uuid.UUID = connection.execute(
            text(
                "INSERT INTO benchmarks (benchmark_key, name, domain) "
                "VALUES ('motion.scroll', 'Scroll', 'motion-design') RETURNING id"
            )
        ).scalar_one()
        connection.execute(
            text(
                "INSERT INTO benchmark_runs (benchmark_id, skill_version_id, is_baseline, score) "
                "VALUES (:b, NULL, true, 0.6), (:b, :v, false, 0.8), (:b, :w, false, 0.5)"
            ),
            {"b": benchmark, "v": version, "w": weaker},
        )
    with Session(migrated) as session:
        gates = promotion_gates(session, version)
        assert [(gate.name, gate.status) for gate in gates] == [
            ("benchmark", GateStatus.PASSED),
            ("security_review", GateStatus.NOT_BUILT),
        ]
        assert not all_passed(gates)
        assert promotion_gates(session, weaker)[0].status is GateStatus.FAILED
        assert promotion_gates(session, uuid.uuid4())[0].status is GateStatus.FAILED
