from typing import Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel

from core.config import Settings
from core.version import get_version

ComponentState = Literal["ok", "not_configured", "configured_unchecked", "not_built"]

router = APIRouter(prefix="/system", tags=["system"])


class Components(BaseModel):
    api: ComponentState
    database: ComponentState
    cache: ComponentState
    workers: ComponentState
    knowledge_graph: ComponentState


class Health(BaseModel):
    status: Literal["ok"]
    version: str
    phase: str
    components: Components


def _configured(value: object | None) -> ComponentState:
    return "not_configured" if value is None else "configured_unchecked"


@router.get("/health", response_model=Health)
def health(request: Request) -> Health:
    settings: Settings = request.app.state.settings
    return Health(
        status="ok",
        version=get_version(),
        phase="0",
        components=Components(
            api="ok",
            database=_configured(settings.database_url),
            cache=_configured(settings.redis_url),
            workers="not_built",
            knowledge_graph="not_built",
        ),
    )
