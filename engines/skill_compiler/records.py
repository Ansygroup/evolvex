from sqlalchemy import select
from sqlalchemy.orm import Session

from core.db.models import Skill, SkillVersion
from engines.skill_compiler.skill_md import ExportError, SkillDocument, export_name

PLACEHOLDER_INSTRUCTIONS = "SKILL.md"


def from_registry(session: Session, skill_id: str, version: str) -> SkillDocument:
    row = session.execute(
        select(Skill, SkillVersion)
        .join(SkillVersion, SkillVersion.skill_id == Skill.id)
        .where(Skill.skill_id == skill_id, SkillVersion.version == version)
    ).one_or_none()
    if row is None:
        raise ExportError(f"no version {version} of skill {skill_id}")
    skill, skill_version = row
    if not skill_version.description or not skill_version.description.strip():
        raise ExportError("this version has no description; SKILL.md requires one")
    body = skill_version.instructions
    if not body.strip() or body.strip() == PLACEHOLDER_INSTRUCTIONS:
        raise ExportError("this version has no instructions text to export")
    return SkillDocument(
        name=export_name(skill.skill_id),
        description=skill_version.description,
        body=body,
        metadata={
            "evolvex-skill-id": skill.skill_id,
            "evolvex-version": skill_version.version,
            "evolvex-status": skill_version.status,
        },
    )
