"""Loop guards. Each limit is enforced in code and raises GuardTrippedError when crossed."""

from enum import StrEnum

from core.planning.schemas import MAX_DEPTH, MAX_QUEUED_TASKS

MAX_ITERATIONS_CAP = 50
DEFAULT_MAX_ITERATIONS = 10
TIMEOUT_CAP_SECONDS = 3600
DEFAULT_TIMEOUT_SECONDS = 300
RESEARCH_TASKS_CAP = 100
DEFAULT_RESEARCH_TASKS = 10


class Guard(StrEnum):
    MAX_ITERATIONS = "max_iterations"
    TIMEOUT = "timeout"
    BUDGET = "budget"
    MAX_DEPTH = "max_depth"
    MAX_QUEUED = "max_queued"


class GuardTrippedError(Exception):
    def __init__(self, guard: Guard, limit: int) -> None:
        super().__init__(f"{guard.value} limit {limit} reached")
        self.guard = guard
        self.limit = limit


def check_iterations(used: int, limit: int) -> None:
    if used >= limit:
        raise GuardTrippedError(Guard.MAX_ITERATIONS, limit)


def check_deadline(now: float, deadline: float, timeout_seconds: int) -> None:
    if now >= deadline:
        raise GuardTrippedError(Guard.TIMEOUT, timeout_seconds)


def check_budget(spent: int, limit: int) -> None:
    if spent > limit:
        raise GuardTrippedError(Guard.BUDGET, limit)


def from_research_guard(guard: str) -> GuardTrippedError:
    if guard == Guard.MAX_DEPTH:
        return GuardTrippedError(Guard.MAX_DEPTH, MAX_DEPTH)
    return GuardTrippedError(Guard.MAX_QUEUED, MAX_QUEUED_TASKS)
