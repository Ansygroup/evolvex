import hashlib
import json
from pathlib import Path

import pytest

from evaluation.benchmarks import assets, cases, runner


def test_case_file_is_pinned() -> None:
    case_set = cases.load("text.slugify.core")
    assert case_set.sha256 == cases.PINNED["text.slugify.core"]
    assert len(case_set.cases) == 14


def test_changed_case_file_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    source = cases.CASES_DIR / "text.slugify.core.json"
    doc = json.loads(source.read_text(encoding="utf-8"))
    doc["cases"][0]["expected"] = "changed"
    (tmp_path / "text.slugify.core.json").write_text(json.dumps(doc), encoding="utf-8")
    monkeypatch.setattr(cases, "CASES_DIR", tmp_path)
    with pytest.raises(cases.CaseSetError, match="pinned sha256"):
        cases.load("text.slugify.core")


def test_unknown_benchmark_is_refused() -> None:
    with pytest.raises(cases.CaseSetError, match="unknown benchmark"):
        cases.load("nothing.here")


def test_first_numbers_baseline_and_candidate() -> None:
    case_set = cases.load("text.slugify.core")
    baseline = runner.run(case_set, "text.slugify@0.1.0", assets.slugify_v1)
    candidate = runner.run(case_set, "text.slugify@0.2.0", assets.slugify_v2)
    assert (baseline.passed, baseline.total) == (7, 14)
    assert (candidate.passed, candidate.total) == (14, 14)
    assert candidate.pass_rate > baseline.pass_rate


def test_runner_records_errors_and_mismatches() -> None:
    case_set = cases.load("text.slugify.core")

    def broken(text: str) -> str:
        if not text:
            raise ValueError("empty")
        return text

    result = runner.run(case_set, "broken", broken)
    by_id = {case.case_id: case for case in result.cases}
    assert by_id["empty"].error == "ValueError"
    assert by_id["punctuation"].error == "mismatch"
    assert by_id["punctuation"].got == "Hello, World!"
    assert result.metrics()["case_set_sha256"] == case_set.sha256


def test_only_allowlisted_assets_run() -> None:
    with pytest.raises(assets.AssetError):
        assets.resolve([{"kind": "python", "entry": "os:system"}])
    with pytest.raises(assets.AssetError):
        assets.resolve([{"kind": "builtin", "entry": "text.slugify@9.9.9"}])
    entry, _ = assets.resolve([{"kind": "builtin", "entry": "text.slugify@0.2.0"}])
    assert entry == "text.slugify@0.2.0"


HELDOUT = "text.slugify.heldout"


def test_heldout_file_is_pinned_and_separate() -> None:
    held = cases.load(HELDOUT)
    core = cases.load("text.slugify.core")
    assert held.sha256 == cases.PINNED[HELDOUT]
    assert (held.version, held.skill_id, len(held.cases)) == ("1.0.0", "text.slugify", 34)
    assert {case.input for case in held.cases} & {case.input for case in core.cases} == {""}


def test_changed_heldout_file_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    doc = json.loads((cases.CASES_DIR / f"{HELDOUT}.json").read_text(encoding="utf-8"))
    doc["cases"][-1]["expected"] = "a---b"
    (tmp_path / f"{HELDOUT}.json").write_text(json.dumps(doc), encoding="utf-8")
    monkeypatch.setattr(cases, "CASES_DIR", tmp_path)
    with pytest.raises(cases.CaseSetError, match="pinned sha256"):
        cases.load(HELDOUT)


def test_heldout_numbers_baseline_and_candidate() -> None:
    held = cases.load(HELDOUT)
    baseline = runner.run(held, "text.slugify@0.1.0", assets.slugify_v1)
    candidate = runner.run(held, "text.slugify@0.2.0", assets.slugify_v2)
    assert (baseline.passed, baseline.total) == (8, 34)
    assert (candidate.passed, candidate.total) == (33, 34)
    assert [case.case_id for case in candidate.cases if not case.passed] == ["mixed-separators"]


def test_offline_command_runs_each_pinned_benchmark(capsys: pytest.CaptureFixture[str]) -> None:
    from evaluation.benchmarks import __main__ as cli

    assert cli.main([]) == 0
    out = capsys.readouterr().out
    assert "text.slugify.core 1.0.0" in out and f"{HELDOUT} 1.0.0" in out
    assert "text.slugify@0.2.0: 33/34 passed (97.1%); failed: mixed-separators" in out
    assert "text.slugify@0.2.0: 19/20 passed (95.0%); failed: dunder-file" in out
    assert "text.slugify@0.3.0: 20/20 passed (100.0%); failed: none" in out
    assert cli.main(["nothing.here"]) == 2


FRESH = "text.slugify.fresh"


def test_fresh_file_is_pinned_and_shares_no_input() -> None:
    fresh = cases.load(FRESH)
    assert fresh.sha256 == cases.PINNED[FRESH]
    assert (fresh.version, fresh.skill_id, len(fresh.cases)) == ("1.0.0", "text.slugify", 20)
    earlier = {
        case.input for key in ("text.slugify.core", HELDOUT) for case in cases.load(key).cases
    }
    assert not {case.input for case in fresh.cases} & earlier


def test_changed_fresh_file_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    doc = json.loads((cases.CASES_DIR / f"{FRESH}.json").read_text(encoding="utf-8"))
    doc["cases"][2]["expected"] = "init--py"
    (tmp_path / f"{FRESH}.json").write_text(json.dumps(doc), encoding="utf-8")
    monkeypatch.setattr(cases, "CASES_DIR", tmp_path)
    with pytest.raises(cases.CaseSetError, match="pinned sha256"):
        cases.load(FRESH)


def test_fresh_numbers_baseline_and_candidate() -> None:
    fresh = cases.load(FRESH)
    baseline = runner.run(fresh, "text.slugify@0.1.0", assets.slugify_v1)
    candidate = runner.run(fresh, "text.slugify@0.2.0", assets.slugify_v2)
    assert (baseline.passed, baseline.total) == (1, 20)
    assert (candidate.passed, candidate.total) == (19, 20)
    assert [case.case_id for case in candidate.cases if not case.passed] == ["dunder-file"]


PINS_BEFORE_030 = {
    "text.slugify.core": "cc46a24cb82f34f23a50014ae87271846c84c4a409d43769ea7ac48c997d70d6",
    "text.slugify.heldout": "4edc185a2b19411814e26e7a4fd86603e60113143f9c3741017d32e6dbcc4848",
    "text.slugify.fresh": "b35e71babc444997d2fc74cc2025203360fb0a0cde355e33008d50c87fab47a4",
}


def test_030_changed_no_case_file() -> None:
    assert cases.PINNED == PINS_BEFORE_030
    for key, digest in PINS_BEFORE_030.items():
        assert hashlib.sha256((cases.CASES_DIR / f"{key}.json").read_bytes()).hexdigest() == digest


def test_030_numbers_on_every_set() -> None:
    expected = {"text.slugify.core": 14, HELDOUT: 34, FRESH: 20}
    for key, total in expected.items():
        case_set = cases.load(key)
        result = runner.run(case_set, "text.slugify@0.3.0", assets.slugify_v3)
        assert (result.passed, result.total) == (total, total), key


def test_020_is_unchanged_by_030() -> None:
    assert assets.BUILTIN["text.slugify@0.2.0"] is assets.slugify_v2
    assert assets.slugify_v2("a - _ . b") == "a---b"
    assert assets.slugify_v3("a - _ . b") == "a-b"
