from typing import Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel

from core.config import Settings
from core.db.engine import database_reachable
from core.version import get_version

ComponentState = Literal["ok", "unreachable", "not_configured", "configured_unchecked", "not_built"]

router = APIRouter(prefix="/system", tags=["system"])


class Components(BaseModel):
    api: ComponentState
    database: ComponentState
    cache: ComponentState
    workers: ComponentState
    knowledge_graph: ComponentState


class Health(BaseModel):
    status: Literal["ok", "degraded"]
    version: str
    phase: str
    components: Components


def _configured(value: object | None) -> ComponentState:
    return "not_configured" if value is None else "configured_unchecked"


def _database(request: Request) -> ComponentState:
    engine = request.app.state.db_engine
    if engine is None:
        return "not_configured"
    return "ok" if database_reachable(engine) else "unreachable"


@router.get("/health", response_model=Health)
def health(request: Request) -> Health:
    settings: Settings = request.app.state.settings
    database = _database(request)
    return Health(
        status="degraded" if database == "unreachable" else "ok",
        version=get_version(),
        phase="0",
        components=Components(
            api="ok",
            database=database,
            cache=_configured(settings.redis_url),
            workers=_configured(settings.redis_url),
            knowledge_graph="not_built",
        ),
    )
