import ast
import sys
from pathlib import Path

import pytest

from engines.skill_compiler import __main__ as cli
from engines.skill_compiler import examples, skill_md, validate
from evaluation.benchmarks import assets, cases, runner

PACKAGE = Path(skill_md.__file__).resolve().parent
EXAMPLE = PACKAGE / "examples" / "text-slugify" / "SKILL.md"
GOOD = EXAMPLE.read_text(encoding="utf-8")


def _errors(text: str, dir_name: str | None = "text-slugify") -> list[str]:
    return [p.message for p in validate.validate_text(text, dir_name) if p.level == "error"]


def _with(old: str, new: str) -> str:
    assert old in GOOD
    return GOOD.replace(old, new, 1)


def test_example_export_matches_the_committed_file(tmp_path: Path) -> None:
    target = skill_md.write(examples.TEXT_SLUGIFY, tmp_path)
    assert target == tmp_path / "text-slugify" / "SKILL.md"
    assert target.read_bytes() == EXAMPLE.read_bytes()


def test_committed_example_is_valid() -> None:
    assert validate.validate_text(GOOD, "text-slugify") == []
    assert cli.main(["validate", str(EXAMPLE.parent)]) == 0


def test_example_benchmark_claim_matches_a_real_run() -> None:
    case_set = cases.load("text.slugify.core")
    candidate = runner.run(case_set, "text.slugify@0.3.0", assets.slugify_v3)
    baseline = runner.run(case_set, "text.slugify@0.1.0", assets.slugify_v1)
    claim = examples.TEXT_SLUGIFY.metadata["evolvex-benchmark"]
    assert f"{candidate.passed}/{candidate.total}" in claim
    assert f"{baseline.passed}/{baseline.total}" in claim
    assert (candidate.passed, baseline.passed, candidate.total) == (14, 7, 14)


def test_example_heldout_claim_matches_a_real_run() -> None:
    held = cases.load("text.slugify.heldout")
    candidate = runner.run(held, "text.slugify@0.3.0", assets.slugify_v3)
    baseline = runner.run(held, "text.slugify@0.1.0", assets.slugify_v1)
    claim = examples.TEXT_SLUGIFY.metadata["evolvex-benchmark-heldout"]
    assert claim.startswith(f"text.slugify.heldout {held.version}: ")
    score = f"{candidate.passed}/{candidate.total} vs 0.1.0 {baseline.passed}/{baseline.total}"
    assert score in claim
    assert f"passes {candidate.passed} of {candidate.total}" in examples.TEXT_SLUGIFY.body


def test_example_fresh_claim_matches_a_real_run() -> None:
    fresh = cases.load("text.slugify.fresh")
    candidate = runner.run(fresh, "text.slugify@0.3.0", assets.slugify_v3)
    previous = runner.run(fresh, "text.slugify@0.2.0", assets.slugify_v2)
    baseline = runner.run(fresh, "text.slugify@0.1.0", assets.slugify_v1)
    meta = examples.TEXT_SLUGIFY.metadata
    assert meta["evolvex-version"] == "0.3.0"
    assert meta["evolvex-runnable-asset"] in assets.BUILTIN
    claim = meta["evolvex-benchmark-fresh"]
    assert claim.startswith(f"text.slugify.fresh {fresh.version}: ")
    score = f"{candidate.passed}/{candidate.total} vs 0.1.0 {baseline.passed}/{baseline.total}"
    assert score in claim
    body = examples.TEXT_SLUGIFY.body
    assert f"this version passes {candidate.passed} of {candidate.total}; 0.1.0 passes " in body
    assert f"0.2.0 passes {previous.passed}\nof {previous.total}" in body


def test_export_name_maps_dots_to_hyphens() -> None:
    assert skill_md.export_name("text.slugify") == "text-slugify"
    with pytest.raises(skill_md.ExportError):
        skill_md.export_name("a." + "b" * 70)


def test_export_never_overwrites(tmp_path: Path) -> None:
    skill_md.write(examples.TEXT_SLUGIFY, tmp_path)
    with pytest.raises(skill_md.ExportError, match="never overwrites"):
        skill_md.write(examples.TEXT_SLUGIFY, tmp_path)
    assert cli.main(["export", "--example", "text.slugify", "--out", str(tmp_path)]) == 2


def test_export_never_writes_allowed_tools() -> None:
    assert "allowed-tools" not in skill_md.render(examples.TEXT_SLUGIFY)


@pytest.mark.parametrize(
    ("text", "dir_name", "expected"),
    [
        (_with('name: "text-slugify"', 'name: "Text_Slugify"'), "Text_Slugify", "name must be"),
        (_with('name: "text-slugify"', f'name: "{"a" * 65}"'), "a" * 65, "name must be"),
        (_with('name: "text-slugify"', 'name: "-text"'), "-text", "name must be"),
        (_with('name: "text-slugify"', 'name: "text--slugify"'), "text--slugify", "name must be"),
        (GOOD, "other-dir", "must match its directory"),
        (_with('name: "text-slugify"\n', 'name: "text-slugify"\nversion: "1"\n'), None, "unknown"),
        (_with('license: "MIT"\n', 'license: "MIT"\nallowed-tools: "Bash"\n'), None, "allowed"),
        (_with('name: "text-slugify"', "name: text-slugify"), None, "double-quoted"),
        (_with('license: "MIT"\n', ""), None, None),
        (GOOD.replace("---\n", "", 1), None, "must start"),
        (GOOD.replace("\n", "\r\n"), None, "LF"),
        (_with('name: "text-slugify"\n', 'name: "text-slugify"\nname: "x"\n'), None, "duplicate"),
    ],
    ids=[
        "bad-chars",
        "too-long",
        "leading-hyphen",
        "double-hyphen",
        "dir-mismatch",
        "unknown-field",
        "allowed-tools",
        "unquoted-value",
        "license-optional",
        "no-frontmatter",
        "crlf",
        "duplicate-field",
    ],
)
def test_validator_rejects_spec_and_shape_violations(
    text: str, dir_name: str | None, expected: str | None
) -> None:
    errors = _errors(text, dir_name)
    if expected is None:
        assert errors == []
    else:
        assert any(expected in message for message in errors), errors


def test_description_is_required_and_bounded() -> None:
    lines = GOOD.split("\n")
    missing = "\n".join(line for line in lines if not line.startswith("description:"))
    assert any("description is required" in m for m in _errors(missing))
    assert any("description must be" in m for m in _errors(_blank_description(" ")))
    assert any("description must be" in m for m in _errors(_blank_description("x" * 1025)))
    assert _errors(_blank_description("x" * 1024)) == []


def _blank_description(value: str) -> str:
    lines = [
        f'description: "{value}"' if line.startswith("description:") else line
        for line in GOOD.split("\n")
    ]
    return "\n".join(lines)


def test_fields_out_of_order_and_empty_metadata_are_unsupported() -> None:
    swapped = _with('license: "MIT"\n', "").replace(
        "---\n\n# Slugify", 'license: "MIT"\n---\n\n# Slugify', 1
    )
    assert any("out of order" in m for m in _errors(swapped))
    head, _, rest = GOOD.partition("metadata:\n")
    empty = head + "metadata:\n" + rest[rest.index("---") :]
    assert any("metadata map is empty" in m for m in _errors(empty))


def test_long_body_is_a_warning_not_an_error() -> None:
    problems = validate.validate_text(GOOD + "line\n" * 600, "text-slugify")
    assert [p.level for p in problems] == ["warning"]


def test_validate_reports_a_missing_skill_file(tmp_path: Path) -> None:
    assert cli.main(["validate", str(tmp_path)]) == 1


@pytest.mark.parametrize("module", [skill_md, validate])
def test_format_modules_use_the_standard_library_only(module: object) -> None:
    tree = ast.parse(Path(str(getattr(module, "__file__", ""))).read_text(encoding="utf-8"))
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots.update(alias.name.split(".")[0] for alias in node.names)
        elif (
            isinstance(node, ast.ImportFrom)
            and node.module
            and not node.module.startswith("engines.skill_compiler")
        ):
            roots.add(node.module.split(".")[0])
    assert roots <= set(sys.stdlib_module_names), roots - set(sys.stdlib_module_names)
