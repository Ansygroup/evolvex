"""Evolution cycles: queue, cancel, run with loop guards, history."""

import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from core.db.enums import TaskStatus
from core.db.models import EvolutionCycle
from core.event_bus import Event, EventBus, EventType, bus
from core.orchestration import guards
from core.orchestration.lifecycle import TERMINAL, transition
from core.orchestration.schemas import CycleCancel, CycleStart
from core.planning import research

WORKER = "worker"
SUBJECT = "evolution_cycle"
ACTIVE = (TaskStatus.QUEUED.value, TaskStatus.RUNNING.value)


@dataclass(frozen=True)
class StepOutcome:
    done: bool
    research_tasks_queued: int = 0


Step = Callable[[Session, EvolutionCycle], StepOutcome]


class CycleRejectedError(Exception):
    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


def planner_stub(session: Session, cycle: EvolutionCycle) -> StepOutcome:
    return StepOutcome(done=True)


def create_cycle(session: Session, data: CycleStart, *, events: EventBus = bus) -> EvolutionCycle:
    busy = session.scalar(
        select(func.count()).select_from(EvolutionCycle).where(EvolutionCycle.status.in_(ACTIVE))
    )
    if busy:
        raise CycleRejectedError(409, "an evolution cycle is already queued or running")
    cycle = EvolutionCycle(
        requested_by=data.requested_by,
        max_iterations=data.max_iterations,
        timeout_seconds=data.timeout_seconds,
        budget=data.budget.model_dump(),
    )
    session.add(cycle)
    try:
        session.flush()
    except IntegrityError:
        session.rollback()
        raise CycleRejectedError(409, "an evolution cycle is already queued or running") from None
    events.publish(
        session,
        Event(
            type=EventType.CYCLE_QUEUED,
            actor=data.requested_by,
            subject_type=SUBJECT,
            subject_id=str(cycle.id),
            details={
                "max_iterations": data.max_iterations,
                "timeout_seconds": data.timeout_seconds,
                "budget": cycle.budget,
            },
        ),
    )
    session.commit()
    session.refresh(cycle)
    return cycle


def cancel_cycle(
    session: Session, cycle_id: uuid.UUID, data: CycleCancel, *, events: EventBus = bus
) -> EvolutionCycle:
    cycle = session.get(EvolutionCycle, cycle_id, with_for_update=True)
    if cycle is None:
        raise CycleRejectedError(404, "evolution cycle not found")
    if TaskStatus(cycle.status) in TERMINAL:
        raise CycleRejectedError(409, f"evolution cycle is already {cycle.status}")
    transition(session, events, cycle, SUBJECT, TaskStatus.CANCELLED, actor=data.requested_by)
    session.commit()
    session.refresh(cycle)
    return cycle


def _finish(
    session: Session,
    events: EventBus,
    cycle: EvolutionCycle,
    status: TaskStatus,
    result: dict[str, Any],
) -> None:
    cycle.result = result
    transition(session, events, cycle, SUBJECT, status, actor=WORKER, details=result)
    session.commit()


def run_cycle(
    session: Session,
    cycle_id: uuid.UUID,
    *,
    step: Step = planner_stub,
    clock: Callable[[], float] = time.monotonic,
    events: EventBus = bus,
) -> EvolutionCycle | None:
    cycle = session.get(EvolutionCycle, cycle_id, with_for_update=True)
    if cycle is None or cycle.status != TaskStatus.QUEUED.value:
        session.rollback()
        return cycle
    transition(session, events, cycle, SUBJECT, TaskStatus.RUNNING, actor=WORKER)
    session.commit()
    deadline = clock() + cycle.timeout_seconds
    limit = int(cycle.budget.get("max_research_tasks", 0))
    spent = 0
    try:
        while True:
            session.refresh(cycle)
            if cycle.status != TaskStatus.RUNNING.value:
                return cycle
            guards.check_iterations(cycle.iterations_used, cycle.max_iterations)
            guards.check_deadline(clock(), deadline, cycle.timeout_seconds)
            try:
                outcome = step(session, cycle)
            except research.ResearchRejectedError as error:
                if error.guard is None:
                    raise
                raise guards.from_research_guard(error.guard) from None
            cycle.iterations_used += 1
            spent += outcome.research_tasks_queued
            guards.check_budget(spent, limit)
            session.commit()
            if outcome.done:
                break
    except guards.GuardTrippedError as tripped:
        details = {"guard": tripped.guard.value, "limit": tripped.limit}
        events.publish(
            session,
            Event(
                type=EventType.GUARD_TRIPPED,
                actor=WORKER,
                subject_type=SUBJECT,
                subject_id=str(cycle.id),
                details=details,
            ),
        )
        result = details | {"iterations": cycle.iterations_used, "research_tasks_queued": spent}
        _finish(session, events, cycle, TaskStatus.FAILED, result | {"engine": "not_built"})
        return cycle
    except Exception as error:
        session.rollback()
        session.refresh(cycle)
        result = {"engine": "not_built", "error": type(error).__name__}
        _finish(session, events, cycle, TaskStatus.FAILED, result)
        return cycle
    result = {
        "engine": "not_built",
        "iterations": cycle.iterations_used,
        "research_tasks_queued": spent,
    }
    _finish(session, events, cycle, TaskStatus.DONE, result)
    return cycle


def list_history(
    session: Session, *, status: TaskStatus | None, limit: int, offset: int
) -> tuple[list[EvolutionCycle], int]:
    conditions = [] if status is None else [EvolutionCycle.status == status.value]
    total = session.scalar(select(func.count()).select_from(EvolutionCycle).where(*conditions))
    rows = session.scalars(
        select(EvolutionCycle)
        .where(*conditions)
        .order_by(EvolutionCycle.created_at.desc(), EvolutionCycle.id)
        .limit(limit)
        .offset(offset)
    ).all()
    return list(rows), total or 0
