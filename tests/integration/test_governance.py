import uuid

import pytest
from sqlalchemy import Engine, text
from sqlalchemy.exc import IntegrityError

from core.db.seeds import AGENT_ROLES


def _fails(engine: Engine, sql: str) -> None:
    with engine.connect() as connection, pytest.raises(IntegrityError):
        connection.execute(text(sql))


def test_agent_roles_are_seeded_with_no_tools_or_permissions(migrated: Engine) -> None:
    with migrated.connect() as connection:
        rows = connection.execute(
            text("SELECT id, key, allowed_tools, permissions FROM agent_roles ORDER BY id")
        ).all()
    assert [(row.id, row.key) for row in rows] == [(role.id, role.key) for role in AGENT_ROLES]
    assert all(row.allowed_tools == [] and row.permissions == [] for row in rows)


def test_approvals_cannot_be_self_approved_or_undocumented(migrated: Engine) -> None:
    base = (
        "INSERT INTO approvals (kind, status, subject_type, subject_id, requested_by, "
        "requested_by_kind, decided_by, decided_by_kind, decided_at) VALUES "
    )
    req = "'purchase', 'approved', 'book', 'b1', 'director', 'agent'"
    _fails(migrated, base + f"({req}, 'director', 'human', now())")
    _fails(migrated, base + f"({req}, NULL, NULL, NULL)")
    _fails(migrated, base + f"({req}, 'director2', 'agent', now())")
    _fails(
        migrated, base + "('spend', 'pending', 'book', 'b1', 'director', 'agent', NULL, NULL, NULL)"
    )
    with migrated.begin() as connection:
        connection.execute(
            text(
                base + "('external_publish', 'approved', 'skill', 's1', 'director', 'agent', "
                "'ansy', 'human', now())"
            )
        )


def test_one_fixed_baseline_per_benchmark(migrated: Engine) -> None:
    with migrated.begin() as connection:
        benchmark: uuid.UUID = connection.execute(
            text(
                "INSERT INTO benchmarks (benchmark_key, name, domain) "
                "VALUES ('web.3d-site', '3D site', 'web-development') RETURNING id"
            )
        ).scalar_one()
        connection.execute(
            text("INSERT INTO benchmark_runs (benchmark_id, is_baseline) VALUES (:b, true)"),
            {"b": benchmark},
        )
    _fails(
        migrated,
        f"INSERT INTO benchmark_runs (benchmark_id, is_baseline) VALUES ('{benchmark}', true)",
    )
    _fails(
        migrated,
        f"INSERT INTO benchmark_runs (benchmark_id, is_baseline) VALUES ('{benchmark}', false)",
    )
