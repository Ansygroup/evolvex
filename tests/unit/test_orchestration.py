from datetime import datetime
from typing import Any, cast

import pytest
from pydantic import ValidationError
from sqlalchemy.orm import Session

from core.db.enums import TaskStatus
from core.db.models import AuditLog, ResearchTask
from core.event_bus import Event, EventBus, EventType
from core.orchestration import guards
from core.orchestration.lifecycle import ALLOWED, TERMINAL, InvalidTransitionError, transition
from core.orchestration.schemas import CycleStart


class FakeSession:
    def __init__(self) -> None:
        self.added: list[Any] = []

    def add(self, row: Any) -> None:
        self.added.append(row)


def test_guards_trip_at_their_limits() -> None:
    guards.check_iterations(9, 10)
    with pytest.raises(guards.GuardTrippedError) as tripped:
        guards.check_iterations(10, 10)
    assert tripped.value.guard is guards.Guard.MAX_ITERATIONS
    guards.check_deadline(99.0, 100.0, 300)
    with pytest.raises(guards.GuardTrippedError) as tripped:
        guards.check_deadline(100.0, 100.0, 300)
    assert (tripped.value.guard, tripped.value.limit) == (guards.Guard.TIMEOUT, 300)
    guards.check_budget(10, 10)
    with pytest.raises(guards.GuardTrippedError) as tripped:
        guards.check_budget(11, 10)
    assert tripped.value.guard is guards.Guard.BUDGET
    assert guards.from_research_guard("max_depth").limit == 5
    assert guards.from_research_guard("max_queued").limit == 100


def test_cycle_limits_are_capped() -> None:
    assert CycleStart(requested_by="director").max_iterations == 10
    for bad in (
        {"max_iterations": 51},
        {"max_iterations": 0},
        {"timeout_seconds": 3601},
        {"budget": {"max_research_tasks": 101}},
        {"engine": "on"},
    ):
        with pytest.raises(ValidationError):
            CycleStart.model_validate({"requested_by": "director"} | bad)


def test_terminal_states_have_no_way_out() -> None:
    for state in TERMINAL:
        assert ALLOWED[state] == frozenset()
    assert ALLOWED[TaskStatus.QUEUED] == {TaskStatus.RUNNING, TaskStatus.CANCELLED}


def test_transition_stamps_times_and_publishes_to_the_audit_log() -> None:
    session = FakeSession()
    seen: list[Event] = []
    events = EventBus()
    events.subscribe(EventType.TASK_RUNNING, seen.append)
    task = ResearchTask(status="queued", goal="g", level="discovery", requested_by="d", depth=0)
    transition(cast(Session, session), events, task, "research_task", TaskStatus.RUNNING, actor="w")
    assert task.status == "running"
    assert isinstance(task.started_at, datetime) and task.finished_at is None
    transition(cast(Session, session), events, task, "research_task", TaskStatus.DONE, actor="w")
    assert isinstance(task.finished_at, datetime)
    actions = [row.action for row in session.added if isinstance(row, AuditLog)]
    assert actions == ["research_task.running", "research_task.done"]
    assert [event.type for event in seen] == [EventType.TASK_RUNNING]
    with pytest.raises(InvalidTransitionError):
        transition(
            cast(Session, session), events, task, "research_task", TaskStatus.RUNNING, actor="w"
        )
