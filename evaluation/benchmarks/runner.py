import time
from dataclasses import asdict, dataclass

from evaluation.benchmarks.assets import TextSkill
from evaluation.benchmarks.cases import CaseSet

RUNNER_VERSION = "1"
CASE_TIME_LIMIT_MS = 200.0
SHOWN_OUTPUT = 200


@dataclass(frozen=True)
class CaseResult:
    case_id: str
    passed: bool
    duration_ms: float
    error: str | None = None
    got: str | None = None


@dataclass(frozen=True)
class RunResult:
    benchmark_key: str
    case_set_version: str
    case_set_sha256: str
    runner_version: str
    entry: str
    passed: int
    total: int
    cases: tuple[CaseResult, ...]

    @property
    def pass_rate(self) -> float:
        return self.passed / self.total

    def metrics(self) -> dict[str, object]:
        return {
            "passed": self.passed,
            "total": self.total,
            "pass_rate": self.pass_rate,
            "benchmark_key": self.benchmark_key,
            "case_set_version": self.case_set_version,
            "case_set_sha256": self.case_set_sha256,
            "runner_version": self.runner_version,
            "entry": self.entry,
            "cases": [asdict(case) for case in self.cases],
        }


def run(case_set: CaseSet, entry: str, skill: TextSkill) -> RunResult:
    results: list[CaseResult] = []
    for case in case_set.cases:
        started = time.perf_counter()
        try:
            got = skill(case.input)
        except Exception as error:
            elapsed = (time.perf_counter() - started) * 1000
            results.append(CaseResult(case.case_id, False, elapsed, type(error).__name__))
            continue
        elapsed = (time.perf_counter() - started) * 1000
        if elapsed > CASE_TIME_LIMIT_MS:
            results.append(CaseResult(case.case_id, False, elapsed, "time limit"))
        elif got == case.expected:
            results.append(CaseResult(case.case_id, True, elapsed))
        else:
            shown = got[:SHOWN_OUTPUT] if isinstance(got, str) else type(got).__name__
            results.append(CaseResult(case.case_id, False, elapsed, "mismatch", shown))
    passed = sum(1 for result in results if result.passed)
    return RunResult(
        benchmark_key=case_set.benchmark_key,
        case_set_version=case_set.version,
        case_set_sha256=case_set.sha256,
        runner_version=RUNNER_VERSION,
        entry=entry,
        passed=passed,
        total=len(results),
        cases=tuple(results),
    )
