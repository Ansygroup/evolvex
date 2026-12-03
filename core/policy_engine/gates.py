import uuid
from dataclasses import dataclass
from enum import StrEnum

from sqlalchemy import select
from sqlalchemy.orm import Session, aliased

from core.db.models import BenchmarkRun


class GateStatus(StrEnum):
    PASSED = "passed"
    FAILED = "failed"
    NOT_BUILT = "not_built"


@dataclass(frozen=True)
class Gate:
    name: str
    status: GateStatus
    reason: str


def benchmark_gate(session: Session, version_id: uuid.UUID) -> Gate:
    baseline = aliased(BenchmarkRun)
    rows = session.execute(
        select(BenchmarkRun.score, baseline.score)
        .outerjoin(
            baseline,
            (baseline.benchmark_id == BenchmarkRun.benchmark_id) & baseline.is_baseline,
        )
        .where(BenchmarkRun.skill_version_id == version_id, BenchmarkRun.is_baseline.is_(False))
    ).all()
    if not rows:
        return Gate("benchmark", GateStatus.FAILED, "no benchmark run recorded for this version")
    for score, baseline_score in rows:
        if score is None or baseline_score is None:
            return Gate("benchmark", GateStatus.FAILED, "a run or its fixed baseline has no score")
        if score <= baseline_score:
            return Gate("benchmark", GateStatus.FAILED, "a run does not beat its fixed baseline")
    return Gate("benchmark", GateStatus.PASSED, f"{len(rows)} run(s) beat their fixed baseline")


def security_review_gate(session: Session, version_id: uuid.UUID) -> Gate:
    return Gate("security_review", GateStatus.NOT_BUILT, "security review is not built yet")


def promotion_gates(session: Session, version_id: uuid.UUID) -> list[Gate]:
    return [benchmark_gate(session, version_id), security_review_gate(session, version_id)]


def all_passed(gates: list[Gate]) -> bool:
    return all(gate.status is GateStatus.PASSED for gate in gates)
