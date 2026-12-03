import uuid
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from core.db.enums import ActorKind
from core.db.models.registry import SEMVER_PATTERN


class TestRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    version: str = Field(max_length=64, pattern=SEMVER_PATTERN)
    benchmark_key: str = Field(min_length=1, max_length=200)
    requested_by: str = Field(min_length=1, max_length=100)
    requested_by_kind: Literal[ActorKind.AGENT, ActorKind.HUMAN]
    baseline: bool = False


class RunScore(BaseModel):
    run_id: uuid.UUID
    version: str | None
    passed: int
    total: int
    pass_rate: float


class TestOutcome(BaseModel):
    benchmark_key: str
    case_set_version: str
    case_set_sha256: str
    run: RunScore
    baseline: RunScore | None
    comparison: Literal["baseline", "beats", "ties", "worse", "no_baseline"]
    failed_cases: list[str]
