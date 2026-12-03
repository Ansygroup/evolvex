from typing import Annotated

from fastapi import APIRouter, HTTPException, Path

from apps.api.deps import Limit, Offset, SearchText, SessionDep
from core.db.enums import SkillStatus
from core.db.models.registry import SKILL_ID_PATTERN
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


@router.get("/{skill_id}", response_model=SkillDetail)
def detail(
    skill_id: Annotated[str, Path(max_length=200, pattern=SKILL_ID_PATTERN)],
    session: SessionDep,
) -> SkillDetail:
    found = service.get_detail(session, skill_id)
    if found is None:
        raise HTTPException(status_code=404, detail="skill not found")
    return found
