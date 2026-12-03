from sqlalchemy import func, select
from sqlalchemy.orm import Session

from core.db import audit
from core.db.enums import ResearchLevel, TaskStatus
from core.db.models import ResearchTask
from core.planning.schemas import MAX_DEPTH, MAX_QUEUED_TASKS, ResearchStart


class ResearchRejectedError(Exception):
    def __init__(self, status_code: int, detail: str, guard: str | None = None) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail
        self.guard = guard


def start(session: Session, data: ResearchStart) -> ResearchTask:
    depth = 0
    if data.parent_id is not None:
        parent = session.get(ResearchTask, data.parent_id)
        if parent is None:
            raise ResearchRejectedError(404, "parent research task not found")
        depth = parent.depth + 1
        if depth > MAX_DEPTH:
            raise ResearchRejectedError(422, f"research depth limit is {MAX_DEPTH}", "max_depth")
    queued = session.scalar(
        select(func.count())
        .select_from(ResearchTask)
        .where(ResearchTask.status == TaskStatus.QUEUED.value)
    )
    if (queued or 0) >= MAX_QUEUED_TASKS:
        raise ResearchRejectedError(
            409, f"queue limit of {MAX_QUEUED_TASKS} research tasks reached", "max_queued"
        )
    task = ResearchTask(
        parent_id=data.parent_id,
        goal=data.goal,
        domain=data.domain,
        level=data.level.value,
        status=TaskStatus.QUEUED.value,
        requested_by=data.requested_by,
        depth=depth,
        budget=data.budget.model_dump(),
    )
    session.add(task)
    session.flush()
    audit.record(
        session,
        actor=data.requested_by,
        action="research_task.queued",
        subject_type="research_task",
        subject_id=str(task.id),
        details={"level": data.level.value, "depth": depth},
    )
    session.commit()
    session.refresh(task)
    return task


def list_tasks(
    session: Session,
    *,
    status: TaskStatus | None,
    level: ResearchLevel | None,
    limit: int,
    offset: int,
) -> tuple[list[ResearchTask], int]:
    conditions = []
    if status is not None:
        conditions.append(ResearchTask.status == status.value)
    if level is not None:
        conditions.append(ResearchTask.level == level.value)
    total = session.scalar(select(func.count()).select_from(ResearchTask).where(*conditions)) or 0
    rows = session.scalars(
        select(ResearchTask)
        .where(*conditions)
        .order_by(ResearchTask.created_at.desc(), ResearchTask.id)
        .limit(limit)
        .offset(offset)
    ).all()
    return list(rows), total
