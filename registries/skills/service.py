import re

from sqlalchemy import exists, func, or_, select
from sqlalchemy.orm import Session

from core.db.enums import SkillStatus
from core.db.models import Skill, SkillVersion
from registries.skills.schemas import (
    Provenance,
    Quality,
    SkillDetail,
    SkillRecord,
    SkillSummary,
    VersionSummary,
)
from registries.sources.service import like_pattern

SEMVER = re.compile(r"^(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?$")


def semver_key(version: str) -> tuple[int, int, int, int, str]:
    match = SEMVER.match(version)
    if match is None:
        return (-1, -1, -1, -1, version)
    major, minor, patch, pre = match.groups()
    return (int(major), int(minor), int(patch), 0 if pre else 1, pre or "")


def _versions(session: Session, skill: Skill) -> list[SkillVersion]:
    rows = session.scalars(select(SkillVersion).where(SkillVersion.skill_id == skill.id)).all()
    return sorted(rows, key=lambda row: semver_key(row.version), reverse=True)


def _record(skill: Skill, version: SkillVersion) -> SkillRecord:
    return SkillRecord(
        skill_id=skill.skill_id,
        name=skill.name,
        domain=skill.domain,
        version=version.version,
        status=SkillStatus(version.status),
        description=version.description,
        knowledge_refs=version.knowledge_refs,
        source_refs=version.source_refs,
        instructions=version.instructions,
        assets=version.assets,
        dependencies=version.dependencies,
        tests=version.tests,
        benchmarks=version.benchmarks,
        permissions=version.permissions,
        provenance=Provenance.model_validate(version.provenance),
        quality=Quality(score=version.quality_score, last_evaluated_at=version.last_evaluated_at),
    )


def get_detail(session: Session, skill_id: str) -> SkillDetail | None:
    skill = session.scalar(select(Skill).where(Skill.skill_id == skill_id))
    if skill is None:
        return None
    versions = _versions(session, skill)
    active = next((v for v in versions if v.status == SkillStatus.ACTIVE.value), None)
    current = active or (versions[0] if versions else None)
    reason = "active" if active else ("latest" if current else "none")
    return SkillDetail(
        skill_id=skill.skill_id,
        name=skill.name,
        domain=skill.domain,
        current=_record(skill, current) if current else None,
        current_reason=reason,
        versions=[
            VersionSummary(version=v.version, status=SkillStatus(v.status), created_at=v.created_at)
            for v in versions
        ],
    )


def search(
    session: Session,
    *,
    query: str | None,
    domain: str | None,
    status: SkillStatus | None,
    limit: int,
    offset: int,
) -> tuple[list[SkillSummary], int]:
    conditions = []
    if query:
        pattern = like_pattern(query)
        conditions.append(
            or_(Skill.skill_id.ilike(pattern, escape="\\"), Skill.name.ilike(pattern, escape="\\"))
        )
    if domain:
        conditions.append(Skill.domain == domain)
    if status is not None:
        conditions.append(
            exists().where(SkillVersion.skill_id == Skill.id, SkillVersion.status == status.value)
        )
    total = session.scalar(select(func.count()).select_from(Skill).where(*conditions)) or 0
    skills = session.scalars(
        select(Skill).where(*conditions).order_by(Skill.skill_id).limit(limit).offset(offset)
    ).all()
    items = []
    for skill in skills:
        versions = _versions(session, skill)
        active = next((v for v in versions if v.status == SkillStatus.ACTIVE.value), None)
        items.append(
            SkillSummary(
                skill_id=skill.skill_id,
                name=skill.name,
                domain=skill.domain,
                active_version=active.version if active else None,
                latest_version=versions[0].version if versions else None,
                version_count=len(versions),
            )
        )
    return items, total
