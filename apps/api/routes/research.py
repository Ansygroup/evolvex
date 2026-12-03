from fastapi import APIRouter, HTTPException

from apps.api.deps import Limit, Offset, SessionDep
from core.db.enums import ResearchLevel, TaskStatus
from core.planning import research
from core.planning.schemas import ResearchStart, ResearchStarted, ResearchTaskOut, ResearchTaskPage

router = APIRouter(prefix="/research", tags=["research"])


@router.post("/start", response_model=ResearchStarted, status_code=201)
def start(data: ResearchStart, session: SessionDep) -> ResearchStarted:
    try:
        task = research.start(session, data)
    except research.ResearchRejectedError as error:
        raise HTTPException(status_code=error.status_code, detail=error.detail) from None
    return ResearchStarted(task=ResearchTaskOut.model_validate(task))


@router.get("/tasks", response_model=ResearchTaskPage)
def tasks(
    session: SessionDep,
    status: TaskStatus | None = None,
    level: ResearchLevel | None = None,
    limit: Limit = 20,
    offset: Offset = 0,
) -> ResearchTaskPage:
    rows, total = research.list_tasks(
        session, status=status, level=level, limit=limit, offset=offset
    )
    return ResearchTaskPage(
        items=[ResearchTaskOut.model_validate(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )
