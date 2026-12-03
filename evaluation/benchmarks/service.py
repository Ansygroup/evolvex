from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from core.db import audit
from core.db.enums import ActorKind
from core.db.models import Benchmark, BenchmarkRun, Skill, SkillVersion
from core.policy_engine.permissions import Permission, authorize
from core.policy_engine.states import Actor
from evaluation.benchmarks import assets, cases, runner
from evaluation.benchmarks.schemas import RunScore, TestOutcome, TestRequest


class BenchmarkError(Exception):
    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


def _version(session: Session, skill_id: str, version: str) -> SkillVersion:
    skill = session.scalar(select(Skill).where(Skill.skill_id == skill_id))
    if skill is None:
        raise BenchmarkError(404, "skill not found")
    found = session.scalar(
        select(SkillVersion).where(
            SkillVersion.skill_id == skill.id, SkillVersion.version == version
        )
    )
    if found is None:
        raise BenchmarkError(404, "version not found")
    return found


def _benchmark(session: Session, case_set: cases.CaseSet) -> Benchmark:
    spec = {
        "case_set_version": case_set.version,
        "case_set_sha256": case_set.sha256,
        "case_count": len(case_set.cases),
        "skill_id": case_set.skill_id,
        "match": "exact",
    }
    found = session.scalar(
        select(Benchmark).where(Benchmark.benchmark_key == case_set.benchmark_key)
    )
    if found is None:
        found = Benchmark(
            benchmark_key=case_set.benchmark_key,
            name=case_set.name,
            domain=case_set.domain,
            description=case_set.description,
            spec=spec,
        )
        session.add(found)
        session.flush()
    elif found.spec.get("case_set_sha256") != case_set.sha256:
        raise BenchmarkError(409, "stored benchmark was recorded with a different case set")
    return found


def _score(run: BenchmarkRun, version: str | None) -> RunScore:
    metrics = run.metrics
    return RunScore(
        run_id=run.id,
        version=version,
        passed=int(metrics["passed"]),
        total=int(metrics["total"]),
        pass_rate=float(metrics["pass_rate"]),
    )


def _baseline(session: Session, benchmark: Benchmark) -> RunScore | None:
    row = session.execute(
        select(BenchmarkRun, SkillVersion.version)
        .outerjoin(SkillVersion, SkillVersion.id == BenchmarkRun.skill_version_id)
        .where(BenchmarkRun.benchmark_id == benchmark.id, BenchmarkRun.is_baseline)
    ).first()
    return None if row is None else _score(row[0], row[1])


def test_version(session: Session, skill_id: str, data: TestRequest) -> TestOutcome:
    actor = Actor(ActorKind(data.requested_by_kind), data.requested_by)
    allowed = authorize(actor, Permission.SKILL_TEST)
    if not allowed.allowed:
        raise BenchmarkError(403, allowed.reason)
    if data.baseline and actor.kind is not ActorKind.HUMAN:
        raise BenchmarkError(403, "only a human can fix a benchmark's baseline")
    try:
        case_set = cases.load(data.benchmark_key)
    except cases.CaseSetError as error:
        status = 404 if str(error) == "unknown benchmark" else 409
        raise BenchmarkError(status, str(error)) from None
    if case_set.skill_id != skill_id:
        raise BenchmarkError(409, "this benchmark is for another skill")
    version = _version(session, skill_id, data.version)
    try:
        entry, skill = assets.resolve(version.assets)
    except assets.AssetError as error:
        raise BenchmarkError(422, str(error)) from None
    benchmark = _benchmark(session, case_set)
    baseline = _baseline(session, benchmark)
    if data.baseline and baseline is not None:
        raise BenchmarkError(409, "this benchmark already has its fixed baseline")
    result = runner.run(case_set, entry, skill)
    record = BenchmarkRun(
        benchmark_id=benchmark.id,
        skill_version_id=version.id,
        is_baseline=data.baseline,
        metrics=result.metrics(),
        score=result.pass_rate,
    )
    session.add(record)
    try:
        session.flush()
    except IntegrityError:
        session.rollback()
        raise BenchmarkError(409, "this benchmark already has its fixed baseline") from None
    score = _score(record, version.version)
    if data.baseline:
        comparison = "baseline"
    elif baseline is None:
        comparison = "no_baseline"
    elif score.pass_rate > baseline.pass_rate:
        comparison = "beats"
    elif score.pass_rate == baseline.pass_rate:
        comparison = "ties"
    else:
        comparison = "worse"
    audit.record(
        session,
        actor=data.requested_by,
        action="benchmark.baseline" if data.baseline else "benchmark.run",
        subject_type="skill_version",
        subject_id=str(version.id),
        details={
            "benchmark_key": case_set.benchmark_key,
            "run_id": str(record.id),
            "passed": result.passed,
            "total": result.total,
            "comparison": comparison,
        },
    )
    session.commit()
    return TestOutcome(
        benchmark_key=case_set.benchmark_key,
        case_set_version=case_set.version,
        case_set_sha256=case_set.sha256,
        run=score,
        baseline=None if data.baseline else baseline,
        comparison=comparison,
        failed_cases=[case.case_id for case in result.cases if not case.passed],
    )
