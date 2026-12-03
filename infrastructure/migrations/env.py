from alembic import context
from sqlalchemy import create_engine, pool

from core.config import Settings
from core.db.engine import sqlalchemy_url
from core.db.models import Base

config = context.config


def _url() -> str:
    explicit = config.attributes.get("url")
    if isinstance(explicit, str) and explicit:
        return sqlalchemy_url(explicit)
    configured = Settings().database_url
    if configured is None:
        raise RuntimeError("EVOLVEX_DATABASE_URL is not set")
    return sqlalchemy_url(configured.get_secret_value())


def run_offline() -> None:
    context.configure(url=_url(), target_metadata=Base.metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_online() -> None:
    engine = create_engine(_url(), poolclass=pool.NullPool)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


if context.is_offline_mode():
    run_offline()
else:
    run_online()
