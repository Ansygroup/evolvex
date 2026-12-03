"""Typed in-process event bus. Every published event is written to the audit log."""

from collections.abc import Callable
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from core.db import audit


class EventType(StrEnum):
    CYCLE_QUEUED = "evolution_cycle.queued"
    CYCLE_RUNNING = "evolution_cycle.running"
    CYCLE_DONE = "evolution_cycle.done"
    CYCLE_FAILED = "evolution_cycle.failed"
    CYCLE_CANCELLED = "evolution_cycle.cancelled"
    TASK_RUNNING = "research_task.running"
    TASK_DONE = "research_task.done"
    TASK_FAILED = "research_task.failed"
    TASK_CANCELLED = "research_task.cancelled"
    GUARD_TRIPPED = "guard.tripped"


class Event(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    type: EventType
    actor: str = Field(min_length=1, max_length=100)
    subject_type: str
    subject_id: str
    details: dict[str, Any] = Field(default_factory=dict)


Handler = Callable[[Event], None]


class EventBus:
    def __init__(self) -> None:
        self._handlers: dict[EventType, list[Handler]] = {}

    def subscribe(self, event_type: EventType, handler: Handler) -> None:
        self._handlers.setdefault(event_type, []).append(handler)

    def publish(self, session: Session, event: Event) -> None:
        audit.record(
            session,
            actor=event.actor,
            action=event.type.value,
            subject_type=event.subject_type,
            subject_id=event.subject_id,
            details=event.details,
        )
        for handler in self._handlers.get(event.type, []):
            handler(event)


bus = EventBus()

__all__ = ["Event", "EventBus", "EventType", "Handler", "bus"]
