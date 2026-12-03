"""Static checks of the Docker Compose stack. No Docker is needed: nothing is built or started."""

import re
from pathlib import Path
from typing import Any

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
COMPOSE_TEXT = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
COMPOSE: dict[str, Any] = yaml.safe_load(COMPOSE_TEXT)
SERVICES: dict[str, dict[str, Any]] = COMPOSE["services"]
DOCKERFILE = (ROOT / "infrastructure" / "docker" / "Dockerfile").read_text(encoding="utf-8")
DOCKERIGNORE = (ROOT / ".dockerignore").read_text(encoding="utf-8").split()
ENV_EXAMPLE = (ROOT / ".env.example").read_text(encoding="utf-8").splitlines()

SECRET_WORDS = ("PASSWORD", "SECRET", "TOKEN", "KEY")
APP_SERVICES = ("migrate", "api", "worker")
VAR = re.compile(r"\$\{([A-Z0-9_]+)(:\?|:-|\?|-)?([^}]*)\}")


def interpolate(text: str, env: dict[str, str]) -> str:
    def one(match: re.Match[str]) -> str:
        name, op, arg = match.group(1), match.group(2), match.group(3)
        value = env.get(name, "")
        if op == ":?" and not value:
            raise ValueError(f"{name}: {arg}")
        if op == ":-" and not value:
            return arg
        return value

    return VAR.sub(one, text)


def test_expected_services() -> None:
    assert set(SERVICES) == {"postgres", "redis", "migrate", "api", "worker"}


def test_published_ports_bind_to_loopback_only() -> None:
    published = {name: s.get("ports", []) for name, s in SERVICES.items() if s.get("ports")}
    assert set(published) == {"api"}
    for ports in published.values():
        for port in ports:
            assert isinstance(port, str)
            assert port.startswith("127.0.0.1:"), port


def test_images_are_pinned_and_match_ci() -> None:
    assert SERVICES["postgres"]["image"] == "pgvector/pgvector:pg17"
    assert SERVICES["redis"]["image"] == "redis:7"
    for service in SERVICES.values():
        image = service["image"]
        assert ":" in image
        assert not image.endswith(":latest")
    from_lines = [line for line in DOCKERFILE.splitlines() if line.startswith("FROM ")]
    assert from_lines == ["FROM python:3.12-slim-bookworm"]


def test_every_long_running_service_has_a_healthcheck() -> None:
    for name in ("postgres", "redis", "api", "worker"):
        assert SERVICES[name]["healthcheck"]["test"], name
    assert "healthcheck" not in SERVICES["migrate"]


def test_migrations_run_once_before_api_and_worker() -> None:
    assert SERVICES["migrate"]["command"] == ["alembic", "upgrade", "head"]
    assert SERVICES["migrate"]["restart"] == "no"
    assert SERVICES["migrate"]["depends_on"]["postgres"]["condition"] == "service_healthy"
    for name in ("api", "worker"):
        depends = SERVICES[name]["depends_on"]
        assert depends["migrate"]["condition"] == "service_completed_successfully"
        assert depends["redis"]["condition"] == "service_healthy"


def test_secrets_only_come_from_required_variables() -> None:
    for name, service in SERVICES.items():
        for key, value in service.get("environment", {}).items():
            if any(word in key for word in SECRET_WORDS):
                assert re.fullmatch(r"\$\{[A-Z0-9_]+:\?[^}]+\}", str(value)), (name, key)
    url = SERVICES["api"]["environment"]["EVOLVEX_DATABASE_URL"]
    assert url.startswith("postgresql://evolvex:${EVOLVEX_POSTGRES_PASSWORD:?")
    for match in VAR.finditer(COMPOSE_TEXT):
        if any(word in match.group(1) for word in SECRET_WORDS):
            assert match.group(2) == ":?", match.group(0)


def test_compose_refuses_to_start_without_the_password() -> None:
    with pytest.raises(ValueError, match="EVOLVEX_POSTGRES_PASSWORD"):
        interpolate(COMPOSE_TEXT, {})
    with pytest.raises(ValueError, match="EVOLVEX_POSTGRES_PASSWORD"):
        interpolate(COMPOSE_TEXT, {"EVOLVEX_POSTGRES_PASSWORD": ""})
    resolved = yaml.safe_load(interpolate(COMPOSE_TEXT, {"EVOLVEX_POSTGRES_PASSWORD": "pw1"}))
    env = resolved["services"]["worker"]["environment"]
    assert env["EVOLVEX_DATABASE_URL"] == "postgresql://evolvex:pw1@postgres:5432/evolvex"
    assert resolved["services"]["api"]["ports"] == ["127.0.0.1:8000:8000"]


def test_data_lives_in_named_volumes() -> None:
    assert set(COMPOSE["volumes"]) == {"evolvex-postgres", "evolvex-redis"}
    for service in SERVICES.values():
        for volume in service.get("volumes", []):
            source = volume.split(":", 1)[0]
            assert source in COMPOSE["volumes"], volume


def test_app_containers_drop_privileges() -> None:
    for name in APP_SERVICES:
        assert SERVICES[name]["cap_drop"] == ["ALL"]
        assert "no-new-privileges:true" in SERVICES[name]["security_opt"]
    users = [line.split()[1] for line in DOCKERFILE.splitlines() if line.startswith("USER ")]
    assert users == ["10001:10001"]


def test_image_carries_no_secrets_or_local_env() -> None:
    for line in DOCKERFILE.splitlines():
        if line.startswith(("ENV ", "ARG ")):
            assert not any(word in line.upper() for word in SECRET_WORDS), line
    assert "COPY . " not in DOCKERFILE
    for entry in (".env", ".env.*", ".git", ".venv", "tests"):
        assert entry in DOCKERIGNORE, entry


def test_env_example_has_an_empty_password() -> None:
    lines = [line for line in ENV_EXAMPLE if line.startswith("EVOLVEX_POSTGRES_PASSWORD")]
    assert lines == ["EVOLVEX_POSTGRES_PASSWORD="]
