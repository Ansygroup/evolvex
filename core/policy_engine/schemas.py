import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from core.db.enums import ActorKind, ApprovalKind, ApprovalStatus
from core.db.models.registry import SEMVER_PATTERN
from core.policy_engine.gates import GateStatus


class PromotionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    version: str | None = Field(default=None, max_length=64, pattern=SEMVER_PATTERN)
    requested_by: str = Field(min_length=1, max_length=100)
    requested_by_kind: Literal[ActorKind.AGENT, ActorKind.HUMAN]
    reason: str | None = Field(default=None, max_length=2000)


class DecisionIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    decision: Literal[ApprovalStatus.APPROVED, ApprovalStatus.REJECTED]
    decided_by: str = Field(min_length=1, max_length=100)
    actor_kind: ActorKind
    reason: str | None = Field(default=None, max_length=2000)


class ApprovalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    kind: ApprovalKind
    status: ApprovalStatus
    subject_type: str
    subject_id: str
    payload: dict[str, Any]
    reason: str | None
    requested_by: str
    requested_by_kind: ActorKind
    decided_by: str | None
    decided_by_kind: ActorKind | None
    decided_at: datetime | None
    consumed_at: datetime | None
    created_at: datetime


class GateOut(BaseModel):
    name: str
    status: GateStatus
    reason: str


class PromotionOutcome(BaseModel):
    applied: bool
    reason: str
    gates: list[GateOut]


class DecisionResult(BaseModel):
    approval: ApprovalOut
    promotion: PromotionOutcome | None


class ApprovalPage(BaseModel):
    items: list[ApprovalOut]
    total: int
    limit: int
    offset: int
