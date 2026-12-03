import os
import uuid
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine, make_url, text

from core.db.engine import sqlalchemy_url

ROOT = Path(__file__).resolve().parents[2]
ADMIN_URL = os.environ.get("EVOLVEX_DATABASE_URL", "").strip()

HERE = Path(__file__).resolve().parent


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    if ADMIN_URL:
        return
    skip = pytest.mark.skip(reason="EVOLVEX_DATABASE_URL is not set")
    for item in items:
        if HERE in item.path.parents:
            item.add_marker(skip)


@pytest.fixture
def scratch_url() -> Iterator[str]:
    admin = create_engine(sqlalchemy_url(ADMIN_URL), isolation_level="AUTOCOMMIT")
    name = f"evolvex_test_{uuid.uuid4().hex[:12]}"
    with admin.connect() as connection:
        connection.execute(text(f'CREATE DATABASE "{name}"'))
    try:
        yield (
            make_url(sqlalchemy_url(ADMIN_URL))
            .set(database=name)
            .render_as_string(hide_password=False)
        )
    finally:
        with admin.connect() as connection:
            connection.execute(text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))
        admin.dispose()


@pytest.fixture
def migrated(scratch_url: str) -> Iterator[Engine]:
    config = Config(str(ROOT / "alembic.ini"))
    config.attributes["url"] = scratch_url
    command.upgrade(config, "head")
    engine = create_engine(scratch_url)
    try:
        yield engine
    finally:
        engine.dispose()
