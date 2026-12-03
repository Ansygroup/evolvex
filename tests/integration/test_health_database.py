from fastapi.testclient import TestClient
from pydantic import SecretStr

from apps.api import create_app
from core.config import Settings


def test_health_checks_a_real_database(scratch_url: str) -> None:
    settings = Settings(_env_file=None, database_url=SecretStr(scratch_url))
    body = TestClient(create_app(settings)).get("/system/health").json()
    assert body["status"] == "ok"
    assert body["components"]["database"] == "ok"
    assert scratch_url not in str(body)
