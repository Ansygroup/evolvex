from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict

from core.db.enums import LicenseStatus, SkillStatus


class Provenance(BaseModel):
    model_config = ConfigDict(extra="allow")

    verified: bool = False
    license_status: LicenseStatus = LicenseStatus.UNREVIEWED


class Quality(BaseModel):
    score: float = 0
    last_evaluated_at: datetime | None = None


class SkillRecord(BaseModel):
    skill_id: str
    name: str
    domain: str
    version: str
    status: SkillStatus
    description: str | None = None
    knowledge_refs: list[Any]
    source_refs: list[Any]
    instructions: str
    assets: list[Any]
    dependencies: list[Any]
    tests: list[Any]
    benchmarks: list[Any]
    permissions: list[Any]
    provenance: Provenance
    quality: Quality


class VersionSummary(BaseModel):
    version: str
    status: SkillStatus
    created_at: datetime


class SkillDetail(BaseModel):
    skill_id: str
    name: str
    domain: str
    current: SkillRecord | None
    current_reason: Literal["active", "latest", "none"]
    versions: list[VersionSummary]


class SkillSummary(BaseModel):
    skill_id: str
    name: str
    domain: str
    active_version: str | None
    latest_version: str | None
    version_count: int


class SkillPage(BaseModel):
    items: list[SkillSummary]
    total: int
    limit: int
    offset: int
