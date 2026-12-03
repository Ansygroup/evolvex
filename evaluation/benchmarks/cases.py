import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

CASES_DIR = Path(__file__).resolve().parent / "cases"

PINNED: dict[str, str] = {
    "text.slugify.core": "cc46a24cb82f34f23a50014ae87271846c84c4a409d43769ea7ac48c997d70d6",
    "text.slugify.heldout": "4edc185a2b19411814e26e7a4fd86603e60113143f9c3741017d32e6dbcc4848",
    "text.slugify.fresh": "b35e71babc444997d2fc74cc2025203360fb0a0cde355e33008d50c87fab47a4",
}

MAX_CASES = 500
MAX_TEXT = 10_000


class CaseSetError(Exception):
    pass


@dataclass(frozen=True)
class Case:
    case_id: str
    input: str
    expected: str


@dataclass(frozen=True)
class CaseSet:
    benchmark_key: str
    version: str
    skill_id: str
    domain: str
    name: str
    description: str
    sha256: str
    cases: tuple[Case, ...]


def _text(value: object, label: str) -> str:
    if not isinstance(value, str) or len(value) > MAX_TEXT:
        raise CaseSetError(f"{label} must be text of at most {MAX_TEXT} characters")
    return value


def load(benchmark_key: str, pinned: dict[str, str] = PINNED) -> CaseSet:
    expected_hash = pinned.get(benchmark_key)
    if expected_hash is None:
        raise CaseSetError("unknown benchmark")
    raw = (CASES_DIR / f"{benchmark_key}.json").read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != expected_hash:
        raise CaseSetError("case file does not match its pinned sha256")
    doc = json.loads(raw)
    if doc.get("benchmark_key") != benchmark_key or doc.get("match") != "exact":
        raise CaseSetError("case file header does not match")
    items = doc.get("cases")
    if not isinstance(items, list) or not 0 < len(items) <= MAX_CASES:
        raise CaseSetError(f"a case set holds 1 to {MAX_CASES} cases")
    cases = tuple(
        Case(
            _text(item["id"], "id"),
            _text(item["input"], "input"),
            _text(item["expected"], "expected"),
        )
        for item in items
    )
    if len({case.case_id for case in cases}) != len(cases):
        raise CaseSetError("case ids must be unique")
    return CaseSet(
        benchmark_key=benchmark_key,
        version=_text(doc["case_set_version"], "case_set_version"),
        skill_id=_text(doc["skill_id"], "skill_id"),
        domain=_text(doc["domain"], "domain"),
        name=_text(doc["name"], "name"),
        description=_text(doc["description"], "description"),
        sha256=digest,
        cases=cases,
    )
