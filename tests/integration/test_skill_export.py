import json
import uuid
from pathlib import Path

import pytest
from sqlalchemy import Engine, text

from engines.skill_compiler import __main__ as cli
from engines.skill_compiler import validate

BODY = "# Slugify\n\nTurn a title into a URL slug.\n"


def _seed(engine: Engine, version: str, description: str | None) -> None:
    with engine.begin() as connection:
        skill: uuid.UUID = connection.execute(
            text(
                "INSERT INTO skills (skill_id, name, domain) VALUES ('text.slugify', 'Slugify', "
                "'text') ON CONFLICT (skill_id) DO UPDATE SET name = EXCLUDED.name RETURNING id"
            )
        ).scalar_one()
        connection.execute(
            text(
                "INSERT INTO skill_versions (skill_id, version, status, description, "
                "instructions, permissions) VALUES (:s, :v, 'candidate', :d, :b, "
                "CAST(:p AS jsonb))"
            ),
            {"s": skill, "v": version, "d": description, "b": BODY, "p": json.dumps(["admin"])},
        )


def test_export_from_the_registry(
    migrated: Engine, scratch_url: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _seed(migrated, "0.2.0", "Turns a title into a URL slug.")
    monkeypatch.setenv("EVOLVEX_DATABASE_URL", scratch_url)
    args = ["export", "--skill", "text.slugify", "--version", "0.2.0", "--out", str(tmp_path)]
    assert cli.main(args) == 0
    written = (tmp_path / "text-slugify" / "SKILL.md").read_text(encoding="utf-8")
    assert validate.validate_text(written, "text-slugify") == []
    assert '"evolvex-status": "candidate"' in written
    assert "allowed-tools" not in written
    assert "admin" not in written
    assert written.endswith(BODY)


def test_export_refuses_a_version_without_description(
    migrated: Engine, scratch_url: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _seed(migrated, "0.1.0", None)
    monkeypatch.setenv("EVOLVEX_DATABASE_URL", scratch_url)
    args = ["export", "--skill", "text.slugify", "--version", "0.1.0", "--out", str(tmp_path)]
    assert cli.main(args) == 2
    assert cli.main([*args[:4], "9.9.9", *args[5:]]) == 2
    assert list(tmp_path.iterdir()) == []
