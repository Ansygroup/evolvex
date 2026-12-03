import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DASH = ROOT / "apps" / "dashboard"
SOURCE_SUFFIXES = {".ts", ".tsx", ".mjs", ".css"}
DEFAULT_API = 'DEFAULT_API_URL = "http://127.0.0.1:8000"'


def _package() -> dict[str, object]:
    data: dict[str, object] = json.loads((DASH / "package.json").read_text())
    return data


def _sources() -> dict[str, str]:
    files = {}
    for path in sorted(DASH.rglob("*")):
        if "node_modules" in path.parts or ".next" in path.parts:
            continue
        if path.is_file() and path.suffix in SOURCE_SUFFIXES:
            files[str(path.relative_to(DASH))] = path.read_text()
    return files


def test_dependencies_are_pinned_exactly() -> None:
    package = _package()
    for group in ("dependencies", "devDependencies"):
        versions = package[group]
        assert isinstance(versions, dict) and versions
        for name, version in versions.items():
            assert re.fullmatch(r"\d+\.\d+\.\d+", version), f"{name} {version} is not an exact pin"


def test_lockfile_matches_package_and_uses_npm_registry_only() -> None:
    package = _package()
    lock = json.loads((DASH / "package-lock.json").read_text())
    assert lock["lockfileVersion"] == 3
    root = lock["packages"][""]
    assert root["dependencies"] == package["dependencies"]
    assert root["devDependencies"] == package["devDependencies"]
    for path, entry in lock["packages"].items():
        resolved = entry.get("resolved")
        if path and resolved is not None:
            assert resolved.startswith("https://registry.npmjs.org/"), path


def test_scripts_disable_telemetry_and_bind_to_loopback() -> None:
    scripts = _package()["scripts"]
    assert isinstance(scripts, dict)
    for name in ("dev", "build", "start"):
        assert "NEXT_TELEMETRY_DISABLED=1" in scripts[name], name
    for name in ("dev", "start"):
        assert "--hostname 127.0.0.1" in scripts[name], name


def test_no_outbound_urls_except_the_loopback_api_default() -> None:
    found = []
    for name, text in _sources().items():
        for url in re.findall(r"https?://[^\s\"'`)]+", text):
            found.append((name, url))
    assert found == [("lib/api.ts", "http://127.0.0.1:8000")]
    assert DEFAULT_API in _sources()["lib/api.ts"]


def test_no_external_fonts_scripts_or_analytics() -> None:
    banned = (
        "next/font/google",
        "<script",
        "googletagmanager",
        "posthog",
        "sentry",
        "@vercel/analytics",
    )
    for name, text in _sources().items():
        for word in banned:
            assert word not in text, f"{word} in {name}"


def test_dashboard_is_read_only() -> None:
    methods = []
    for name, text in _sources().items():
        methods += re.findall(r"method:\s*\"([A-Z]+)\"", text)
        for word in ("POST", "PUT", "PATCH", "DELETE", "/promote", "/decide", "/test`", '/test"'):
            assert word not in text, f"{word} in {name}"
    assert methods == ["GET"]
    forms = re.findall(r"<form[^>]*>", "\n".join(_sources().values()))
    assert all('method="get"' in form for form in forms)


def test_security_headers() -> None:
    config = (DASH / "next.config.mjs").read_text()
    assert "poweredByHeader: false" in config
    for directive in (
        "connect-src 'self'",
        "frame-ancestors 'none'",
        "default-src 'self'",
        "form-action 'self'",
    ):
        assert directive in config, directive


def test_build_output_and_local_files_are_ignored() -> None:
    ignored = (DASH / ".gitignore").read_text().split()
    for entry in ("node_modules/", ".next/", "next-env.d.ts"):
        assert entry in ignored, entry


def test_dashboard_stays_out_of_the_python_wheel_and_app_image() -> None:
    pyproject = (ROOT / "pyproject.toml").read_text()
    assert 'exclude = ["apps/dashboard"]' in pyproject
    assert "apps/dashboard" in (ROOT / ".dockerignore").read_text().split()
