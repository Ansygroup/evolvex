import uuid
from typing import Any

import pytest
from sqlalchemy import Engine, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from core.db.models import EvolutionCycle
from core.orchestration import cycles
from core.orchestration.cycles import StepOutcome
from core.orchestration.schemas import CycleCancel, CycleStart
from core.planning import research
from core.planning.schemas import ResearchStart

BODY = {"requested_by": "director"}


def _actions(engine: Engine, subject: str) -> list[str]:
    with engine.connect() as connection:
        rows = connection.execute(
            text("SELECT action FROM audit_log WHERE subject_id = :s ORDER BY id"), {"s": subject}
        )
        return [row[0] for row in rows]


def _run(engine: Engine, step: cycles.Step, **limits: Any) -> EvolutionCycle:
    with Session(engine) as session:
        cycle = cycles.create_cycle(session, CycleStart.model_validate(BODY | limits))
        done = cycles.run_cycle(session, cycle.id, step=step)
        assert done is not None
        session.refresh(done)
        session.expunge(done)
        return done


def test_default_stub_cycle_finishes_and_is_audited(migrated: Engine) -> None:
    cycle = _run(migrated, cycles.planner_stub)
    assert (cycle.status, cycle.iterations_used) == ("done", 1)
    assert cycle.result == {"engine": "not_built", "iterations": 1, "research_tasks_queued": 0}
    assert _actions(migrated, str(cycle.id)) == [
        "evolution_cycle.queued",
        "evolution_cycle.running",
        "evolution_cycle.done",
    ]
    with Session(migrated) as session:
        rows, total = cycles.list_history(session, status=None, limit=20, offset=0)
        assert total == 1 and rows[0].id == cycle.id


def test_only_one_active_cycle_and_cancel(migrated: Engine) -> None:
    with Session(migrated) as session:
        first = cycles.create_cycle(session, CycleStart.model_validate(BODY))
        with pytest.raises(cycles.CycleRejectedError) as busy:
            cycles.create_cycle(session, CycleStart.model_validate(BODY))
        assert busy.value.status_code == 409
        with pytest.raises(IntegrityError), migrated.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO evolution_cycles (requested_by, max_iterations, timeout_seconds) "
                    "VALUES ('raw', 1, 1)"
                )
            )
        cancel = CycleCancel(requested_by="director")
        assert cycles.cancel_cycle(session, first.id, cancel).status == "cancelled"
        with pytest.raises(cycles.CycleRejectedError) as done:
            cycles.cancel_cycle(session, first.id, cancel)
        assert done.value.status_code == 409
        with pytest.raises(cycles.CycleRejectedError) as missing:
            cycles.cancel_cycle(session, uuid.uuid4(), cancel)
        assert missing.value.status_code == 404
        assert cycles.create_cycle(session, CycleStart.model_validate(BODY)).status == "queued"


def test_iteration_guard_stops_a_cycle_that_never_finishes(migrated: Engine) -> None:
    cycle = _run(
        migrated, lambda s, c: StepOutcome(done=False), max_iterations=3, timeout_seconds=5
    )
    assert (cycle.status, cycle.iterations_used) == ("failed", 3)
    assert cycle.result is not None and cycle.result["guard"] == "max_iterations"
    assert "guard.tripped" in _actions(migrated, str(cycle.id))


def test_timeout_guard(migrated: Engine) -> None:
    ticks = iter(range(0, 10_000, 100))
    with Session(migrated) as session:
        cycle = cycles.create_cycle(
            session, CycleStart.model_validate(BODY | {"timeout_seconds": 150})
        )
        cycles.run_cycle(
            session, cycle.id, step=lambda s, c: StepOutcome(done=False), clock=lambda: next(ticks)
        )
        assert cycle.result is not None
        assert (cycle.status, cycle.result["guard"], cycle.iterations_used) == (
            "failed",
            "timeout",
            1,
        )


def _queue(session: Session, parent: uuid.UUID | None = None) -> uuid.UUID:
    data = ResearchStart(goal="find sources", requested_by="director", parent_id=parent)
    task_id: uuid.UUID = research.start(session, data).id
    return task_id


def test_budget_guard(migrated: Engine) -> None:
    def step(session: Session, cycle: EvolutionCycle) -> StepOutcome:
        _queue(session)
        _queue(session)
        return StepOutcome(done=False, research_tasks_queued=2)

    cycle = _run(migrated, step, budget={"max_research_tasks": 3}, timeout_seconds=5)
    assert cycle.result is not None
    assert (cycle.result["guard"], cycle.result["research_tasks_queued"]) == ("budget", 4)


def test_depth_guard(migrated: Engine) -> None:
    chain: list[uuid.UUID] = []

    def step(session: Session, cycle: EvolutionCycle) -> StepOutcome:
        chain.append(_queue(session, chain[-1] if chain else None))
        return StepOutcome(done=False, research_tasks_queued=1)

    cycle = _run(
        migrated, step, max_iterations=20, timeout_seconds=5, budget={"max_research_tasks": 50}
    )
    assert cycle.result is not None
    assert (cycle.result["guard"], cycle.result["limit"], len(chain)) == ("max_depth", 5, 6)


def test_queue_guard(migrated: Engine) -> None:
    with migrated.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO research_tasks (goal, level, requested_by) "
                "SELECT 'g', 'discovery', 'd' FROM generate_series(1, 100)"
            )
        )

    def step(session: Session, cycle: EvolutionCycle) -> StepOutcome:
        _queue(session)
        return StepOutcome(done=False, research_tasks_queued=1)

    cycle = _run(migrated, step)
    assert cycle.result is not None and cycle.result["guard"] == "max_queued"


def test_errors_and_cancelled_cycles(migrated: Engine) -> None:
    def boom(session: Session, cycle: EvolutionCycle) -> StepOutcome:
        raise ValueError("secret detail")

    cycle = _run(migrated, boom)
    assert (cycle.status, cycle.result) == (
        "failed",
        {"engine": "not_built", "error": "ValueError"},
    )
    with Session(migrated) as session:
        queued = cycles.create_cycle(session, CycleStart.model_validate(BODY))
        session.execute(
            text("UPDATE evolution_cycles SET status = 'cancelled' WHERE id = :i"), {"i": queued.id}
        )
        session.commit()
        again = cycles.run_cycle(session, queued.id)
        assert again is not None and (again.status, again.started_at) == ("cancelled", None)
