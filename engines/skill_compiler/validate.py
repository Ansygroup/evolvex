import json
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from engines.skill_compiler.skill_md import (
    COMPATIBILITY_MAX,
    DESCRIPTION_MAX,
    FILENAME,
    NAME_MAX,
    NAME_PATTERN,
)

FIELDS = ("name", "description", "license", "compatibility", "metadata")
BODY_LINES_RECOMMENDED = 500
_DECODER = json.JSONDecoder()


@dataclass(frozen=True)
class Problem:
    level: Literal["error", "warning"]
    message: str


class ShapeError(Exception):
    pass


def _string(line: str, start: int) -> tuple[str, int]:
    try:
        value, end = _DECODER.raw_decode(line, start)
    except json.JSONDecodeError:
        raise ShapeError(f"expected a double-quoted string: {line!r}") from None
    if not isinstance(value, str) or line[start] != '"':
        raise ShapeError(f"expected a double-quoted string: {line!r}")
    return value, end


def _entry(line: str, start: int) -> tuple[str, str]:
    key, end = _string(line, start)
    if not line.startswith(": ", end):
        raise ShapeError(f"expected ': ' after a metadata key: {line!r}")
    value, end = _string(line, end + 2)
    if end != len(line):
        raise ShapeError(f"unexpected text after the value: {line!r}")
    return key, value


def parse(text: str) -> tuple[dict[str, str | dict[str, str]], str]:
    if "\r" in text:
        raise ShapeError("line endings must be LF")
    lines = text.split("\n")
    if not lines or lines[0] != "---":
        raise ShapeError("SKILL.md must start with a '---' frontmatter line")
    try:
        close = lines.index("---", 1)
    except ValueError:
        raise ShapeError("frontmatter is not closed with '---'") from None
    fields: dict[str, str | dict[str, str]] = {}
    rows = lines[1:close]
    index = 0
    while index < len(rows):
        row = rows[index]
        key, sep, _ = row.partition(":")
        if not sep or key not in (*FIELDS, "allowed-tools") or key != key.strip():
            raise ShapeError(f"unknown or unsupported field: {row!r}")
        if key in fields:
            raise ShapeError(f"duplicate field {key!r}")
        if key == "allowed-tools":
            raise ShapeError(
                "allowed-tools is never accepted: permissions come from runtime policy"
            )
        if any(FIELDS.index(key) <= FIELDS.index(seen) for seen in fields):
            raise ShapeError(f"field {key!r} is out of order; expected {', '.join(FIELDS)}")
        if key == "metadata":
            if row != "metadata:":
                raise ShapeError("metadata must be a map on the following lines")
            entries: dict[str, str] = {}
            index += 1
            while index < len(rows) and rows[index].startswith("  "):
                meta_key, meta_value = _entry(rows[index], 2)
                if meta_key in entries:
                    raise ShapeError(f"duplicate metadata key {meta_key!r}")
                entries[meta_key] = meta_value
                index += 1
            if not entries:
                raise ShapeError("metadata map is empty")
            fields[key] = entries
            continue
        if not row.startswith(f"{key}: "):
            raise ShapeError(f"expected '{key}: \"...\"': {row!r}")
        value, end = _string(row, len(key) + 2)
        if end != len(row):
            raise ShapeError(f"unexpected text after the value: {row!r}")
        fields[key] = value
        index += 1
    body = "\n".join(lines[close + 1 :])
    return fields, body


def validate_text(text: str, dir_name: str | None = None) -> list[Problem]:
    try:
        fields, body = parse(text)
    except ShapeError as exc:
        return [Problem("error", f"unsupported frontmatter: {exc}")]
    problems: list[Problem] = []
    name = fields.get("name")
    description = fields.get("description")
    if not isinstance(name, str):
        problems.append(Problem("error", "name is required"))
    elif len(name) > NAME_MAX or not NAME_PATTERN.match(name):
        problems.append(
            Problem("error", "name must be 1-64 characters: a-z, 0-9 and single inner hyphens")
        )
    elif dir_name is not None and name != dir_name:
        problems.append(Problem("error", f"name {name!r} must match its directory {dir_name!r}"))
    if not isinstance(description, str):
        problems.append(Problem("error", "description is required"))
    elif not description.strip() or len(description) > DESCRIPTION_MAX:
        problems.append(Problem("error", "description must be 1-1024 characters and not blank"))
    compatibility = fields.get("compatibility")
    if isinstance(compatibility, str) and not 1 <= len(compatibility) <= COMPATIBILITY_MAX:
        problems.append(Problem("error", "compatibility must be 1-500 characters"))
    if fields.get("license") == "":
        problems.append(Problem("error", "license must not be empty"))
    if not body.strip():
        problems.append(Problem("warning", "body is empty"))
    elif len(body.strip("\n").split("\n")) > BODY_LINES_RECOMMENDED:
        problems.append(Problem("warning", "body is longer than the recommended 500 lines"))
    return problems


def skill_files(path: Path) -> list[Path]:
    if path.is_file():
        return [path] if path.name == FILENAME else []
    if (path / FILENAME).is_file():
        return [path / FILENAME]
    if not path.is_dir():
        return []
    return sorted(child / FILENAME for child in path.iterdir() if (child / FILENAME).is_file())


def validate_path(path: Path) -> list[tuple[Path, list[Problem]]]:
    files = skill_files(path)
    if not files:
        return [(path, [Problem("error", f"no {FILENAME} found")])]
    return [(f, validate_text(f.read_text(encoding="utf-8"), f.parent.name)) for f in files]
