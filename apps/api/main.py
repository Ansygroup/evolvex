from fastapi import FastAPI

from apps.api.routes import system
from core.config import Settings, get_settings
from core.db.engine import create_db_engine
from core.version import get_version


def create_app(settings: Settings | None = None) -> FastAPI:
    app = FastAPI(title="EVOLVEX", version=get_version())
    app.state.settings = settings or get_settings()
    url = app.state.settings.database_url
    app.state.db_engine = create_db_engine(url) if url is not None else None
    app.include_router(system.router)
    return app


app = create_app()
