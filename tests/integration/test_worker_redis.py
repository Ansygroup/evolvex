import json
import os
import uuid

import pytest
import redis
from pydantic import SecretStr

from apps.worker.celery_app import CYCLE_TASK, enqueue_cycle, make_celery
from core.config import Settings

REDIS_URL = os.environ.get("EVOLVEX_REDIS_URL", "").strip()


@pytest.mark.skipif(not REDIS_URL, reason="EVOLVEX_REDIS_URL is not set")
def test_cycle_job_lands_on_the_redis_queue() -> None:
    client = redis.Redis.from_url(REDIS_URL)
    client.delete("celery")
    settings = Settings(_env_file=None, database_url=None, redis_url=SecretStr(REDIS_URL))
    cycle_id = uuid.uuid4()
    try:
        enqueue_cycle(make_celery(settings, None), cycle_id, 60)
        assert client.llen("celery") == 1
        message = json.loads(client.lindex("celery", 0) or b"{}")
        assert message["headers"]["task"] == CYCLE_TASK
        assert message["headers"]["timelimit"] == [90, 60]
        assert str(cycle_id) in message["headers"]["argsrepr"]
    finally:
        client.delete("celery")
        client.close()
