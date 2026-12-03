import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from core.db.enums import TaskStatus
from core.orchestration.guards import (
    DEFAULT_MAX_ITERATIONS,
    DEFAULT_RESEARCH_TASKS,
    DEFAULT_TIMEOUT_SECONDS,
    MAX_ITERATIONS_CAP,
    RESEARCH_TASKS_CAP,
    TIMEOUT_CAP_SECONDS,
)


class CycleBudget(BaseModel):
    model_config = ConfigDict(extra="forbid")

    max_research_tasks: int = Field(default=DEFAULT_RESEARCH_TASKS, ge=0, le=RESEARCH_TASKS_CAP)


class CycleStart(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    requested_by: str = Field(min_length=1, max_length=100)
    max_iterations: int = Field(default=DEFAULT_MAX_ITERATIONS, ge=1, le=MAX_ITERATIONS_CAP)
    timeout_seconds: int = Field(default=DEFAULT_TIMEOUT_SECONDS, ge=1, le=TIMEOUT_CAP_SECONDS)
    budget: CycleBudget = Field(default_factory=CycleBudget)


class CycleCancel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    requested_by: str = Field(min_length=1, max_length=100)


class CycleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    status: TaskStatus
    requested_by: str
    max_iterations: int
    timeout_seconds: int
    iterations_used: int
    budget: dict[str, Any]
    result: dict[str, Any] | None
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None


class CycleQueued(BaseModel):
    cycle: CycleOut
    worker: Literal["queued", "not_configured"]
    engine: Literal["not_built"] = "not_built"


class CyclePage(BaseModel):
    items: list[CycleOut]
    total: int
    limit: int
    offset: int
