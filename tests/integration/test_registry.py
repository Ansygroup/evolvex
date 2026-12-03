import uuid
from collections.abc import Callable
from pathlib import Path

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import Engine, create_engine, inspect, text
from sqlalchemy.exc import DBAPIError, IntegrityError

from core.db.models import Base

TABLES = set(Base.metadata.tables)
ROOT = Path(__file__).resolve().parents[2]


def alembic_config(url: str) -> Config:
    config = Config(str(ROOT / "alembic.ini"))
    config.attributes["url"] = url
    return config


def _fails(engine: Engine, sql: str, error: type[Exception] = IntegrityError) -> None:
    with engine.connect() as connection, pytest.raises(error):
        connection.execute(text(sql))


def _skill_version(
    engine: Engine, add: Callable[..., uuid.UUID], status: str, version: str = "1.0.0"
) -> None:
    with engine.begin() as connection:
        skill: uuid.UUID = connection.execute(
            text(
                "INSERT INTO skills (skill_id, name, domain) VALUES "
                "('motion.parallax-scrolling', 'Parallax Scrolling', 'motion-design') "
                "ON CONFLICT (skill_id) DO UPDATE SET name = EXCLUDED.name RETURNING id"
            )
        ).scalar_one()
        add(connection, skill, version, status)


def test_upgrade_downgrade_upgrade(scratch_url: str) -> None:
    config = alembic_config(scratch_url)
    engine = create_engine(scratch_url)
    try:
        command.upgrade(config, "head")
        assert set(inspect(engine).get_table_names()) >= TABLES
        command.downgrade(config, "base")
        engine.dispose()
        assert set(inspect(engine).get_table_names()) == {"alembic_version"}
        command.upgrade(config, "head")
        engine.dispose()
        assert set(inspect(engine).get_table_names()) >= TABLES
    finally:
        engine.dispose()


def test_models_match_migrations(migrated: Engine) -> None:
    with migrated.connect() as connection:
        assert compare_metadata(MigrationContext.configure(connection), Base.metadata) == []


def test_audit_log_is_append_only(migrated: Engine) -> None:
    with migrated.begin() as connection:
        connection.execute(
            text("INSERT INTO audit_log (actor, action) VALUES ('director', 'cycle.start')")
        )
    for sql in (
        "UPDATE audit_log SET action = 'edited'",
        "DELETE FROM audit_log",
        "TRUNCATE audit_log",
    ):
        _fails(migrated, sql, DBAPIError)
    with migrated.connect() as connection:
        assert connection.execute(text("SELECT count(*) FROM audit_log")).scalar_one() == 1


def test_skill_version_rules(migrated: Engine, add_skill_version: Callable[..., uuid.UUID]) -> None:
    _skill_version(migrated, add_skill_version, "active")
    with migrated.connect() as connection:
        row = connection.execute(
            text("SELECT quality_score, last_evaluated_at, provenance FROM skill_versions")
        ).one()
    assert row.quality_score == 0
    assert row.last_evaluated_at is None
    assert row.provenance == {"verified": False, "license_status": "unreviewed"}
    with pytest.raises(IntegrityError):
        _skill_version(migrated, add_skill_version, "active", "1.1.0")
    with pytest.raises(IntegrityError):
        _skill_version(migrated, add_skill_version, "promoted", "1.2.0")
    with pytest.raises(IntegrityError):
        _skill_version(migrated, add_skill_version, "candidate", "v1")
    _fails(migrated, "INSERT INTO skills (skill_id, name, domain) VALUES ('Bad Id', 'x', 'y')")


def test_knowledge_provenance_and_vectors(migrated: Engine) -> None:
    with migrated.begin() as connection:
        source: uuid.UUID = connection.execute(
            text("INSERT INTO sources (kind, title) VALUES ('book', 'Example') RETURNING id")
        ).scalar_one()
        item: uuid.UUID = connection.execute(
            text(
                "INSERT INTO knowledge_items (source_id, location, knowledge_type, content, "
                "confidence) VALUES (:s, 'ch. 2, p. 14', 'method', 'x', 0.8) RETURNING id"
            ),
            {"s": source},
        ).scalar_one()
        connection.execute(
            text("INSERT INTO embeddings (knowledge_item_id, model, vector) VALUES (:i, 'm', :v)"),
            {"i": item, "v": "[" + ",".join(["0.1"] * 384) + "]"},
        )
        nearest: uuid.UUID = connection.execute(
            text("SELECT knowledge_item_id FROM embeddings ORDER BY vector <=> :v LIMIT 1"),
            {"v": "[" + ",".join(["0.2"] * 384) + "]"},
        ).scalar_one()
    assert nearest == item
    _fails(
        migrated,
        f"INSERT INTO embeddings (knowledge_item_id, model, vector) VALUES ('{item}', 'n', "
        "'[1,2,3]')",
        DBAPIError,
    )
    _fails(
        migrated,
        "INSERT INTO knowledge_items (source_id, knowledge_type, content, confidence) "
        f"VALUES ('{source}', 'rule', 'x', 1.5)",
    )
    _fails(migrated, f"DELETE FROM sources WHERE id = '{source}'")
    _fails(
        migrated,
        "INSERT INTO knowledge_items (source_id, knowledge_type, content, confidence) "
        f"VALUES ('{uuid.uuid4()}', 'rule', 'x', 0.5)",
    )
