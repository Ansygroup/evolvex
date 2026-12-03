import pytest
from fastapi.testclient import TestClient

from apps.api import create_app
from core.config import Settings


def _client(**overrides: str) -> TestClient:
    unset: dict[str, str | None] = {"database_url": None, "redis_url": None}
    settings = Settings.model_validate({**unset, **overrides})
    return TestClient(create_app(settings))


def test_health_reports_api_ok_and_nothing_else_faked() -> None:
    response = _client().get("/system/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["phase"] == "0"
    assert isinstance(body["version"], str) and body["version"]
    assert body["components"] == {
        "api": "ok",
        "database": "not_configured",
        "cache": "not_configured",
        "workers": "not_configured",
        "knowledge_graph": "not_built",
    }


def test_health_reports_unreachable_database_and_unchecked_cache() -> None:
    client = _client(
        database_url="postgresql://evolvex@db.invalid:5432/evolvex",
        redis_url="redis://localhost:6379/0",
    )
    body = client.get("/system/health").json()
    assert body["status"] == "degraded"
    assert body["components"]["database"] == "unreachable"
    assert body["components"]["cache"] == "configured_unchecked"


def test_health_does_not_leak_connection_strings() -> None:
    marker = "leakcheck-7f3a"
    url = f"postgresql://evolvex@db.invalid:5432/{marker}"
    text = _client(database_url=url).get("/system/health").text
    assert marker not in text


def test_empty_env_values_count_as_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("EVOLVEX_DATABASE_URL", "")
    monkeypatch.setenv("EVOLVEX_REDIS_URL", "  ")
    settings = Settings(_env_file=None)
    assert settings.database_url is None
    assert settings.redis_url is None


def test_settings_defaults_bind_to_loopback(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in ("EVOLVEX_API_HOST", "EVOLVEX_API_PORT", "EVOLVEX_ENV"):
        monkeypatch.delenv(key, raising=False)
    settings = Settings(_env_file=None)
    assert settings.api_host == "127.0.0.1"
    assert settings.api_port == 8000
    assert settings.env == "development"


def test_unknown_routes_are_404() -> None:
    assert _client().post("/knowledge/extract").status_code == 404
