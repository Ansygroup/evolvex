import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    Text,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from core.db.base import EMPTY_LIST, EMPTY_OBJECT, Base, created_at_column, uuid_pk_column
from core.db.enums import (
    ActorKind,
    ApprovalKind,
    ApprovalStatus,
    ResearchLevel,
    TaskStatus,
    check_in,
)


class Benchmark(Base):
    __tablename__ = "benchmarks"

    id: Mapped[uuid.UUID] = uuid_pk_column()
    benchmark_key: Mapped[str] = mapped_column(Text, unique=True)
    name: Mapped[str] = mapped_column(Text)
    domain: Mapped[str] = mapped_column(Text, index=True)
    description: Mapped[str | None] = mapped_column(Text)
    spec: Mapped[dict[str, Any]] = mapped_column(server_default=EMPTY_OBJECT)
    created_at: Mapped[datetime] = created_at_column()


class BenchmarkRun(Base):
    __tablename__ = "benchmark_runs"
    __table_args__ = (
        CheckConstraint("is_baseline OR skill_version_id IS NOT NULL", name="baseline_or_version"),
        Index(
            "uq_benchmark_runs_one_baseline",
            "benchmark_id",
            unique=True,
            postgresql_where=text("is_baseline"),
        ),
    )

    id: Mapped[uuid.UUID] = uuid_pk_column()
    benchmark_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("benchmarks.id", ondelete="RESTRICT"), index=True
    )
    skill_version_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("skill_versions.id", ondelete="RESTRICT"), index=True
    )
    is_baseline: Mapped[bool] = mapped_column(server_default=text("false"))
    metrics: Mapped[dict[str, Any]] = mapped_column(server_default=EMPTY_OBJECT)
    score: Mapped[float | None] = mapped_column(Float)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created_at_column()


class ResearchTask(Base):
    __tablename__ = "research_tasks"
    __table_args__ = (
        CheckConstraint(check_in("level", ResearchLevel), name="level"),
        CheckConstraint(check_in("status", TaskStatus), name="status"),
        CheckConstraint("depth >= 0", name="depth"),
    )

    id: Mapped[uuid.UUID] = uuid_pk_column()
    parent_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("research_tasks.id", ondelete="RESTRICT"), index=True
    )
    goal: Mapped[str] = mapped_column(Text)
    domain: Mapped[str | None] = mapped_column(Text)
    level: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, server_default=TaskStatus.QUEUED.value, index=True)
    requested_by: Mapped[str] = mapped_column(Text)
    depth: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    budget: Mapped[dict[str, Any]] = mapped_column(server_default=EMPTY_OBJECT)
    result: Mapped[dict[str, Any] | None] = mapped_column()
    created_at: Mapped[datetime] = created_at_column()
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class EvolutionCycle(Base):
    __tablename__ = "evolution_cycles"
    __table_args__ = (
        CheckConstraint(check_in("status", TaskStatus), name="status"),
        CheckConstraint("max_iterations BETWEEN 1 AND 50", name="max_iterations"),
        CheckConstraint("timeout_seconds BETWEEN 1 AND 3600", name="timeout_seconds"),
        CheckConstraint("iterations_used BETWEEN 0 AND max_iterations", name="iterations_used"),
        Index(
            "uq_evolution_cycles_one_active",
            text("(true)"),
            unique=True,
            postgresql_where=text("status IN ('queued', 'running')"),
        ),
    )

    id: Mapped[uuid.UUID] = uuid_pk_column()
    status: Mapped[str] = mapped_column(Text, server_default=TaskStatus.QUEUED.value, index=True)
    requested_by: Mapped[str] = mapped_column(Text)
    max_iterations: Mapped[int] = mapped_column(Integer)
    timeout_seconds: Mapped[int] = mapped_column(Integer)
    iterations_used: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    budget: Mapped[dict[str, Any]] = mapped_column(server_default=EMPTY_OBJECT)
    result: Mapped[dict[str, Any] | None] = mapped_column()
    created_at: Mapped[datetime] = created_at_column()
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Approval(Base):
    __tablename__ = "approvals"
    __table_args__ = (
        CheckConstraint(check_in("kind", ApprovalKind), name="kind"),
        CheckConstraint(check_in("status", ApprovalStatus), name="status"),
        CheckConstraint(
            "status NOT IN ('approved', 'rejected') OR "
            "(decided_by IS NOT NULL AND decided_at IS NOT NULL)",
            name="decision_recorded",
        ),
        CheckConstraint(
            "status <> 'pending' OR (decided_by IS NULL AND decided_at IS NULL)",
            name="pending_undecided",
        ),
        CheckConstraint(
            "decided_by IS NULL OR decided_by <> requested_by", name="no_self_approval"
        ),
        CheckConstraint(check_in("requested_by_kind", ActorKind), name="requested_by_kind"),
        CheckConstraint(
            "status NOT IN ('approved', 'rejected') OR decided_by_kind = 'human'",
            name="human_decides",
        ),
        CheckConstraint(
            "status <> 'pending' OR decided_by_kind IS NULL", name="pending_no_decider_kind"
        ),
        CheckConstraint(
            "consumed_at IS NULL OR (status = 'approved' AND kind = 'promotion')",
            name="consumed_only_approved_promotion",
        ),
    )

    id: Mapped[uuid.UUID] = uuid_pk_column()
    kind: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(
        Text, server_default=ApprovalStatus.PENDING.value, index=True
    )
    subject_type: Mapped[str] = mapped_column(Text)
    subject_id: Mapped[str] = mapped_column(Text)
    payload: Mapped[dict[str, Any]] = mapped_column(server_default=EMPTY_OBJECT)
    reason: Mapped[str | None] = mapped_column(Text)
    requested_by: Mapped[str] = mapped_column(Text)
    requested_by_kind: Mapped[str] = mapped_column(Text)
    decided_by: Mapped[str | None] = mapped_column(Text)
    decided_by_kind: Mapped[str | None] = mapped_column(Text)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created_at_column()


class AgentRole(Base):
    __tablename__ = "agent_roles"

    id: Mapped[int] = mapped_column(SmallInteger, primary_key=True, autoincrement=False)
    key: Mapped[str] = mapped_column(Text, unique=True)
    name: Mapped[str] = mapped_column(Text)
    purpose_en: Mapped[str] = mapped_column(Text)
    purpose_ar: Mapped[str] = mapped_column(Text)
    allowed_tools: Mapped[list[Any]] = mapped_column(server_default=EMPTY_LIST)
    permissions: Mapped[list[Any]] = mapped_column(server_default=EMPTY_LIST)
    budget: Mapped[dict[str, Any]] = mapped_column(server_default=EMPTY_OBJECT)
    success_criteria: Mapped[list[Any]] = mapped_column(server_default=EMPTY_LIST)
