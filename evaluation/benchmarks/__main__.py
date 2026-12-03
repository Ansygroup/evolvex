import sys

from evaluation.benchmarks import assets, cases, runner


def main(argv: list[str] | None = None) -> int:
    keys = list(sys.argv[1:] if argv is None else argv) or sorted(cases.PINNED)
    for key in keys:
        try:
            case_set = cases.load(key)
        except cases.CaseSetError as error:
            print(f"{key}: refused: {error}")
            return 2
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
