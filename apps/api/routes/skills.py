from typing import Annotated

from fastapi import APIRouter, HTTPException, Path

from apps.api.deps import Limit, Offset, SearchText, SessionDep
from core.db.enums import SkillStatus
from core.db.models.registry import SKILL_ID_PATTERN
from core.policy_engine import approvals
from core.policy_engine.schemas import ApprovalOut, PromotionRequest
from evaluation.benchmarks import service as benchmarks
from evaluation.benchmarks.schemas import TestOutcome, TestRequest
from registries.skills import service
from registries.skills.schemas import SkillDetail, SkillPage

router = APIRouter(prefix="/skills", tags=["skills"])


@router.get("/search", response_model=SkillPage)
def search(
    session: SessionDep,
    q: SearchText = None,
    domain: SearchText = None,
    status: SkillStatus | None = None,
    limit: Limit = 20,
    offset: Offset = 0,
) -> SkillPage:
    items, total = service.search(
        session, query=q, domain=domain, status=status, limit=limit, offset=offset
    )
    return SkillPage(items=items, total=total, limit=limit, offset=offset)


SkillId = Annotated[str, Path(max_length=200, pattern=SKILL_ID_PATTERN)]


@router.get("/{skill_id}", response_model=SkillDetail)
def detail(
    skill_id: SkillId,
    session: SessionDep,
) -> SkillDetail:
    found = service.get_detail(session, skill_id)
    if found is None:
        raise HTTPException(status_code=404, detail="skill not found")
    return found


@router.post("/{skill_id}/promote", response_model=ApprovalOut, status_code=202)
def promote(skill_id: SkillId, data: PromotionRequest, session: SessionDep) -> ApprovalOut:
    try:
        approval = approvals.request_promotion(session, skill_id, data)
    except approvals.ApprovalError as error:
        raise HTTPException(status_code=error.status_code, detail=error.detail) from None
    return ApprovalOut.model_validate(approval)


@router.post("/{skill_id}/test", response_model=TestOutcome)
def test(skill_id: SkillId, data: TestRequest, session: SessionDep) -> TestOutcome:
    try:
        return benchmarks.test_version(session, skill_id, data)
    except benchmarks.BenchmarkError as error:
        raise HTTPException(status_code=error.status_code, detail=error.detail) from None
