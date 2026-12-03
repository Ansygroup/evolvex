from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DBAPIError

from apps.api.routes import approvals, evolution, research, skills, sources, system
from apps.worker.celery_app import make_celery
from core.config import Settings, get_settings
from core.db.engine import create_db_engine, make_session_factory
from core.version import get_version


async def _database_error(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": "database error"})


def create_app(settings: Settings | None = None) -> FastAPI:
    app = FastAPI(title="EVOLVEX", version=get_version())
    app.state.settings = settings or get_settings()
    url = app.state.settings.database_url
    app.state.db_engine = create_db_engine(url) if url is not None else None
    app.state.session_factory = (
        make_session_factory(app.state.db_engine) if app.state.db_engine is not None else None
    )
    app.state.celery = make_celery(app.state.settings, app.state.session_factory)
    app.add_exception_handler(DBAPIError, _database_error)
    app.include_router(system.router)
    app.include_router(sources.router)
    app.include_router(skills.router)
    app.include_router(research.router)
    app.include_router(approvals.router)
    app.include_router(evolution.router)
    return app


app = create_app()
