import json
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

SPEC = "Agent Skills specification, agentskills.io (read 2026-12-03, spec repo commit 83021e2b)"
FILENAME = "SKILL.md"
NAME_PATTERN = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
NAME_MAX = 64
DESCRIPTION_MAX = 1024
COMPATIBILITY_MAX = 500


class ExportError(Exception):
    pass


@dataclass(frozen=True)
class SkillDocument:
    name: str
    description: str
    body: str
    license: str | None = None
    compatibility: str | None = None
    metadata: Mapping[str, str] = field(default_factory=dict)


def export_name(skill_id: str) -> str:
    name = skill_id.replace(".", "-")
    if len(name) > NAME_MAX or not NAME_PATTERN.match(name):
        raise ExportError(f"skill id {skill_id!r} does not map to a valid SKILL.md name")
    return name


def _quoted(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def render(doc: SkillDocument) -> str:
    if not NAME_PATTERN.match(doc.name) or len(doc.name) > NAME_MAX:
        raise ExportError(f"invalid name {doc.name!r}")
    if not doc.description.strip() or len(doc.description) > DESCRIPTION_MAX:
        raise ExportError("description must be 1-1024 characters and not blank")
    if doc.compatibility is not None and not 1 <= len(doc.compatibility) <= COMPATIBILITY_MAX:
        raise ExportError("compatibility must be 1-500 characters")
    lines = ["---", f"name: {_quoted(doc.name)}", f"description: {_quoted(doc.description)}"]
    if doc.license is not None:
        lines.append(f"license: {_quoted(doc.license)}")
    if doc.compatibility is not None:
        lines.append(f"compatibility: {_quoted(doc.compatibility)}")
    if doc.metadata:
        lines.append("metadata:")
        lines.extend(f"  {_quoted(k)}: {_quoted(v)}" for k, v in doc.metadata.items())
    lines.append("---")
    return "\n".join(lines) + "\n\n" + doc.body.strip("\n") + "\n"


def write(doc: SkillDocument, out_dir: Path) -> Path:
    text = render(doc)
    out_dir.mkdir(parents=True, exist_ok=True)
    skill_dir = out_dir / doc.name
    try:
        skill_dir.mkdir()
    except FileExistsError:
        raise ExportError(f"{skill_dir} already exists; export never overwrites") from None
    target = skill_dir / FILENAME
    with target.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    return target
