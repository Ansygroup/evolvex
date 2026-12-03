from typing import Any

import pytest
from pydantic import SecretStr

from apps.worker.celery_app import CYCLE_TASK, make_celery, worker_configured
from core.config import Settings


def _settings(**fields: Any) -> Settings:
    return Settings(_env_file=None, database_url=None, redis_url=None, **fields)


def test_worker_is_configured_only_with_redis_or_eager_mode() -> None:
    assert not worker_configured(_settings())
    assert worker_configured(_settings(worker_eager=True))
    redis = Settings(_env_file=None, redis_url=SecretStr("redis://127.0.0.1:6379/0"))
    assert worker_configured(redis)
    app = make_celery(_settings(worker_eager=True), None)
    assert app.conf.task_always_eager is True
    assert app.conf.accept_content == ["json"]
    assert CYCLE_TASK in app.tasks
    with pytest.raises(RuntimeError):
        app.tasks[CYCLE_TASK].apply(args=["00000000-0000-0000-0000-000000000000"]).get()
