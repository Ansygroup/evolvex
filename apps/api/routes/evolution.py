import uuid

from fastapi import APIRouter, HTTPException, Request

from apps.api.deps import Limit, Offset, SessionDep
from apps.worker.celery_app import enqueue_cycle, worker_configured
from core.db.enums import TaskStatus
from core.orchestration import cycles
from core.orchestration.schemas import CycleCancel, CycleOut, CyclePage, CycleQueued, CycleStart

router = APIRouter(prefix="/evolution", tags=["evolution"])


@router.post("/cycle", response_model=CycleQueued, status_code=202)
def start_cycle(data: CycleStart, session: SessionDep, request: Request) -> CycleQueued:
    try:
        cycle = cycles.create_cycle(session, data)
    except cycles.CycleRejectedError as error:
        raise HTTPException(status_code=error.status_code, detail=error.detail) from None
    if not worker_configured(request.app.state.settings):
        return CycleQueued(cycle=CycleOut.model_validate(cycle), worker="not_configured")
    try:
        enqueue_cycle(request.app.state.celery, cycle.id, cycle.timeout_seconds)
    except Exception:
        raise HTTPException(status_code=503, detail="worker queue error") from None
    session.refresh(cycle)
    return CycleQueued(cycle=CycleOut.model_validate(cycle), worker="queued")


@router.post("/cycle/{cycle_id}/cancel", response_model=CycleOut)
def cancel_cycle(cycle_id: uuid.UUID, data: CycleCancel, session: SessionDep) -> CycleOut:
    try:
        cycle = cycles.cancel_cycle(session, cycle_id, data)
    except cycles.CycleRejectedError as error:
        raise HTTPException(status_code=error.status_code, detail=error.detail) from None
    return CycleOut.model_validate(cycle)


@router.get("/history", response_model=CyclePage)
def history(
    session: SessionDep,
    status: TaskStatus | None = None,
    limit: Limit = 20,
    offset: Offset = 0,
) -> CyclePage:
    rows, total = cycles.list_history(session, status=status, limit=limit, offset=offset)
    return CyclePage(
        items=[CycleOut.model_validate(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )
