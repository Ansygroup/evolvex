"""Job lifecycle for research tasks and evolution cycles."""

from datetime import UTC, datetime
from typing import Any, Protocol

from sqlalchemy.orm import Session

from core.db.enums import TaskStatus
from core.event_bus import Event, EventBus, EventType

TERMINAL = frozenset({TaskStatus.DONE, TaskStatus.FAILED, TaskStatus.CANCELLED})
ALLOWED: dict[TaskStatus, frozenset[TaskStatus]] = {
    TaskStatus.QUEUED: frozenset({TaskStatus.RUNNING, TaskStatus.CANCELLED}),
    TaskStatus.RUNNING: frozenset({TaskStatus.DONE, TaskStatus.FAILED, TaskStatus.CANCELLED}),
    TaskStatus.DONE: frozenset(),
    TaskStatus.FAILED: frozenset(),
    TaskStatus.CANCELLED: frozenset(),
}


class Job(Protocol):
    id: Any
    status: str
    started_at: datetime | None
    finished_at: datetime | None


class InvalidTransitionError(Exception):
    pass


def transition(
    session: Session,
    bus: EventBus,
    job: Job,
    subject_type: str,
    new: TaskStatus,
    *,
    actor: str,
    details: dict[str, Any] | None = None,
) -> None:
    current = TaskStatus(job.status)
    if new not in ALLOWED[current]:
        raise InvalidTransitionError(f"{subject_type} cannot go from {current} to {new}")
    now = datetime.now(UTC)
    if new == TaskStatus.RUNNING:
        job.started_at = now
    if new in TERMINAL:
        job.finished_at = now
    job.status = new.value
    event = EventType(f"{subject_type}.{new.value}")
    bus.publish(
        session,
        Event(
            type=event,
            actor=actor,
            subject_type=subject_type,
            subject_id=str(job.id),
            details=details or {},
        ),
    )
