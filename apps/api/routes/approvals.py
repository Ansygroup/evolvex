import uuid

from fastapi import APIRouter, HTTPException

from apps.api.deps import Limit, Offset, SessionDep
from core.db.enums import ApprovalKind, ApprovalStatus
from core.policy_engine import approvals
from core.policy_engine.schemas import ApprovalOut, ApprovalPage, DecisionIn, DecisionResult

router = APIRouter(prefix="/approvals", tags=["approvals"])


@router.get("", response_model=ApprovalPage)
def list_all(
    session: SessionDep,
    status: ApprovalStatus | None = None,
    kind: ApprovalKind | None = None,
    limit: Limit = 20,
    offset: Offset = 0,
) -> ApprovalPage:
    rows, total = approvals.list_approvals(
        session, status=status, kind=kind, limit=limit, offset=offset
    )
    return ApprovalPage(
        items=[ApprovalOut.model_validate(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post("/{approval_id}/decide", response_model=DecisionResult)
def decide(approval_id: uuid.UUID, data: DecisionIn, session: SessionDep) -> DecisionResult:
    try:
        approval, outcome = approvals.decide(session, approval_id, data)
    except approvals.ApprovalError as error:
        raise HTTPException(status_code=error.status_code, detail=error.detail) from None
    return DecisionResult(approval=ApprovalOut.model_validate(approval), promotion=outcome)
