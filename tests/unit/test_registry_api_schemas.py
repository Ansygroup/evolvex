import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from apps.api import create_app
from core.config import Settings
from core.planning.schemas import ResearchBudget, ResearchStart
from registries.skills.service import semver_key
from registries.sources.schemas import SourceIngest
from registries.sources.service import like_pattern

ROUTES = {
    ("GET", "/system/health"),
    ("POST", "/sources/ingest"),
    ("GET", "/sources/search"),
    ("GET", "/skills/search"),
    ("GET", "/skills/{skill_id}"),
    ("POST", "/research/start"),
    ("GET", "/research/tasks"),
    ("POST", "/skills/{skill_id}/promote"),
    ("POST", "/skills/{skill_id}/test"),
    ("GET", "/approvals"),
    ("POST", "/approvals/{approval_id}/decide"),
    ("POST", "/evolution/cycle"),
    ("POST", "/evolution/cycle/{cycle_id}/cancel"),
    ("GET", "/evolution/history"),
}


def _client() -> TestClient:
    return TestClient(create_app(Settings(_env_file=None, database_url=None, redis_url=None)))


def test_source_ingest_refuses_client_claimed_review() -> None:
    base = {"kind": "book", "title": "Motion Design", "requested_by": "tester"}
    assert SourceIngest.model_validate(base).title == "Motion Design"
    for extra in ({"license_status": "reviewed"}, {"verified": True}):
        with pytest.raises(ValidationError):
            SourceIngest.model_validate(base | extra)
    with pytest.raises(ValidationError):
        SourceIngest.model_validate(base | {"content_sha256": "not-a-hash"})
    with pytest.raises(ValidationError):
        SourceIngest.model_validate(base | {"kind": "pirated"})


def test_research_budget_and_depth_cannot_be_set_freely() -> None:
    with pytest.raises(ValidationError):
        ResearchBudget(max_sources=10_000)
    with pytest.raises(ValidationError):
        ResearchStart.model_validate({"goal": "WebGL", "requested_by": "t", "depth": 0})
    start = ResearchStart.model_validate({"goal": "WebGL basics", "requested_by": "t"})
    assert start.level == "discovery"
    assert start.budget.max_sources == 20


def test_semver_ordering_and_like_escaping() -> None:
    ordered = sorted(["1.0.0", "1.10.0", "1.2.0", "1.10.0-rc.1"], key=semver_key, reverse=True)
    assert ordered == ["1.10.0", "1.10.0-rc.1", "1.2.0", "1.0.0"]
    assert like_pattern("50%_a\\b") == "%50\\%\\_a\\\\b%"


def test_only_the_listed_routes_exist() -> None:
    app = create_app(Settings(_env_file=None, database_url=None, redis_url=None))
    paths = app.openapi()["paths"]
    found = {(method.upper(), path) for path, methods in paths.items() for method in methods}
    assert found == ROUTES


def test_routes_say_plainly_when_no_database_is_configured() -> None:
    client = _client()
    response = client.get("/sources/search")
    assert response.status_code == 503
    assert response.json() == {"detail": "database is not configured"}
    assert client.post("/skills/motion.parallax-scrolling").status_code == 405
