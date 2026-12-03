import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from core.db.enums import ResearchLevel, TaskStatus

MAX_DEPTH = 5
MAX_QUEUED_TASKS = 100


class ResearchBudget(BaseModel):
    model_config = ConfigDict(extra="forbid")

    max_sources: int = Field(default=20, ge=1, le=200)
    max_minutes: int = Field(default=30, ge=1, le=240)
    max_tokens: int = Field(default=200_000, ge=1_000, le=2_000_000)


class ResearchStart(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    goal: str = Field(min_length=3, max_length=2000)
    domain: str | None = Field(default=None, max_length=100)
    level: ResearchLevel = ResearchLevel.DISCOVERY
    parent_id: uuid.UUID | None = None
    budget: ResearchBudget = Field(default_factory=ResearchBudget)
    requested_by: str = Field(min_length=1, max_length=100)


class ResearchTaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    parent_id: uuid.UUID | None
    goal: str
    domain: str | None
    level: ResearchLevel
    status: TaskStatus
    requested_by: str
    depth: int
    budget: dict[str, Any]
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None


class ResearchStarted(BaseModel):
    task: ResearchTaskOut
    engine: Literal["not_built"] = "not_built"


class ResearchTaskPage(BaseModel):
    items: list[ResearchTaskOut]
    total: int
    limit: int
    offset: int
