"""Celery worker app. Redis is the broker; the database is the source of truth for job state."""

import uuid

from celery import Celery
from sqlalchemy.orm import Session, sessionmaker

from core.config import Settings
from core.orchestration import cycles

CYCLE_TASK = "evolvex.run_evolution_cycle"
HARD_LIMIT_MARGIN_SECONDS = 30


def worker_configured(settings: Settings) -> bool:
    return settings.worker_eager or settings.redis_url is not None


def make_celery(settings: Settings, session_factory: sessionmaker[Session] | None) -> Celery:
    broker = "memory://" if settings.redis_url is None else settings.redis_url.get_secret_value()
    app = Celery("evolvex", broker=broker)
    app.conf.update(
        task_always_eager=settings.worker_eager,
        task_eager_propagates=True,
        task_serializer="json",
        accept_content=["json"],
        task_ignore_result=True,
        task_acks_late=True,
        worker_prefetch_multiplier=1,
        broker_connection_retry_on_startup=False,
    )

    @app.task(name=CYCLE_TASK, shared=False)  # type: ignore[untyped-decorator]
    def run_evolution_cycle(cycle_id: str) -> None:
        if session_factory is None:
            raise RuntimeError("database is not configured")
        with session_factory() as session:
            cycles.run_cycle(session, uuid.UUID(cycle_id))

    return app


def enqueue_cycle(app: Celery, cycle_id: uuid.UUID, timeout_seconds: int) -> None:
    app.tasks[CYCLE_TASK].apply_async(
        args=[str(cycle_id)],
        soft_time_limit=timeout_seconds,
        time_limit=timeout_seconds + HARD_LIMIT_MARGIN_SECONDS,
    )
