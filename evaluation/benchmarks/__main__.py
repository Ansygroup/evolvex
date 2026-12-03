import sys

from evaluation.benchmarks import assets, cases, runner


def main() -> int:
    case_set = cases.load("text.slugify.core")
    print(f"benchmark {case_set.benchmark_key} {case_set.version} sha256 {case_set.sha256}")
    for entry, skill in assets.BUILTIN.items():
        result = runner.run(case_set, entry, skill)
        failed = ", ".join(case.case_id for case in result.cases if not case.passed) or "none"
        score = f"{result.passed}/{result.total} passed ({result.pass_rate:.1%})"
        print(f"{entry}: {score}; failed: {failed}")
    print("offline run: nothing stored; POST /skills/{skill_id}/test stores runs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
