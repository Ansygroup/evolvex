"""Governance and evaluation: benchmarks, benchmark runs, research tasks, approvals, agent roles.

Revision ID: 0002
Revises: 0001
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

RESEARCH_LEVELS = ("discovery", "deep", "gap")
TASK_STATUSES = ("queued", "running", "done", "failed", "cancelled")
APPROVAL_KINDS = ("permission_change", "purchase", "external_publish", "promotion")
APPROVAL_STATUSES = ("pending", "approved", "rejected", "expired", "cancelled")
AGENT_ROLES = (
    (1, "director", "Director", "Manages evolution goals", "إدارة أهداف التطور"),
    (2, "gap_analyst", "Gap Analyst", "Finds capability gaps", "اكتشاف النواقص"),
    (3, "domain_scout", "Domain Scout", "Explores domains", "استكشاف التخصصات"),
    (4, "source_hunter", "Source Hunter", "Finds sources", "العثور على المصادر"),
    (5, "source_auditor", "Source Auditor", "Audits sources", "تدقيق المصادر"),
    (6, "reader", "Reader", "Reads and analyses content", "قراءة وتحليل المحتوى"),
    (7, "knowledge_extractor", "Knowledge Extractor", "Extracts knowledge", "استخراج المعرفة"),
    (8, "graph_builder", "Graph Builder", "Builds the knowledge graph", "بناء خريطة المعرفة"),
    (9, "skill_architect", "Skill Architect", "Designs skills", "تصميم المهارات"),
    (10, "skill_builder", "Skill Builder", "Builds skills and code", "إنشاء المهارات والأكواد"),
    (11, "capability_selector", "Capability Selector", "Selects capabilities", "اختيار القدرات"),
    (12, "experimenter", "Experimenter", "Runs experiments", "إجراء التجارب"),
    (
        13,
        "quality_guardian",
        "Quality Guardian",
        "Tests quality and safety",
        "اختبار الجودة والأمان",
    ),
    (
        14,
        "evolution_manager",
        "Evolution Manager",
        "Manages versions and evolution",
        "إدارة الإصدارات والتطور",
    ),
)


def _in(column: str, values: Sequence[str]) -> str:
    return f"{column} IN ({', '.join(repr(value) for value in values)})"


def _uuid(name: str, nullable: bool = False) -> sa.Column[object]:
    return sa.Column(name, postgresql.UUID(as_uuid=True), nullable=nullable)


def _uuid_pk() -> sa.Column[object]:
    return sa.Column(
        "id",
        postgresql.UUID(as_uuid=True),
        primary_key=True,
        server_default=sa.text("gen_random_uuid()"),
    )


def _ts(name: str) -> sa.Column[object]:
    return sa.Column(name, sa.DateTime(timezone=True))


def _created_at() -> sa.Column[object]:
    return sa.Column(
        "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
    )


def _jsonb(name: str, default: str) -> sa.Column[object]:
    return sa.Column(
        name, postgresql.JSONB(), server_default=sa.text(f"'{default}'::jsonb"), nullable=False
    )


def upgrade() -> None:
    op.create_table(
        "benchmarks",
        _uuid_pk(),
        sa.Column("benchmark_key", sa.Text(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("domain", sa.Text(), nullable=False),
        sa.Column("description", sa.Text()),
        _jsonb("spec", "{}"),
        _created_at(),
        sa.PrimaryKeyConstraint("id", name="pk_benchmarks"),
        sa.UniqueConstraint("benchmark_key", name="uq_benchmarks_benchmark_key"),
    )
    op.create_index("ix_benchmarks_domain", "benchmarks", ["domain"])

    op.create_table(
        "benchmark_runs",
        _uuid_pk(),
        _uuid("benchmark_id"),
        _uuid("skill_version_id", nullable=True),
        sa.Column("is_baseline", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        _jsonb("metrics", "{}"),
        sa.Column("score", sa.Float()),
        _ts("started_at"),
        _ts("finished_at"),
        _created_at(),
        sa.PrimaryKeyConstraint("id", name="pk_benchmark_runs"),
        sa.ForeignKeyConstraint(
            ["benchmark_id"],
            ["benchmarks.id"],
            name="fk_benchmark_runs_benchmark_id_benchmarks",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["skill_version_id"],
            ["skill_versions.id"],
            name="fk_benchmark_runs_skill_version_id_skill_versions",
            ondelete="RESTRICT",
        ),
        sa.CheckConstraint(
            "is_baseline OR skill_version_id IS NOT NULL",
            name="ck_benchmark_runs_baseline_or_version",
        ),
    )
    op.create_index("ix_benchmark_runs_benchmark_id", "benchmark_runs", ["benchmark_id"])
    op.create_index("ix_benchmark_runs_skill_version_id", "benchmark_runs", ["skill_version_id"])
    op.create_index(
        "uq_benchmark_runs_one_baseline",
        "benchmark_runs",
        ["benchmark_id"],
        unique=True,
        postgresql_where=sa.text("is_baseline"),
    )

    op.create_table(
        "research_tasks",
        _uuid_pk(),
        _uuid("parent_id", nullable=True),
        sa.Column("goal", sa.Text(), nullable=False),
        sa.Column("domain", sa.Text()),
        sa.Column("level", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), server_default="queued", nullable=False),
        sa.Column("requested_by", sa.Text(), nullable=False),
        sa.Column("depth", sa.Integer(), server_default=sa.text("0"), nullable=False),
        _jsonb("budget", "{}"),
        sa.Column("result", postgresql.JSONB()),
        _created_at(),
        _ts("started_at"),
        _ts("finished_at"),
        sa.PrimaryKeyConstraint("id", name="pk_research_tasks"),
        sa.ForeignKeyConstraint(
            ["parent_id"],
            ["research_tasks.id"],
            name="fk_research_tasks_parent_id_research_tasks",
            ondelete="RESTRICT",
        ),
        sa.CheckConstraint(_in("level", RESEARCH_LEVELS), name="ck_research_tasks_level"),
        sa.CheckConstraint(_in("status", TASK_STATUSES), name="ck_research_tasks_status"),
        sa.CheckConstraint("depth >= 0", name="ck_research_tasks_depth"),
    )
    op.create_index("ix_research_tasks_parent_id", "research_tasks", ["parent_id"])
    op.create_index("ix_research_tasks_status", "research_tasks", ["status"])

    op.create_table(
        "approvals",
        _uuid_pk(),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), server_default="pending", nullable=False),
        sa.Column("subject_type", sa.Text(), nullable=False),
        sa.Column("subject_id", sa.Text(), nullable=False),
        _jsonb("payload", "{}"),
        sa.Column("reason", sa.Text()),
        sa.Column("requested_by", sa.Text(), nullable=False),
        sa.Column("decided_by", sa.Text()),
        _ts("decided_at"),
        _created_at(),
        sa.PrimaryKeyConstraint("id", name="pk_approvals"),
        sa.CheckConstraint(_in("kind", APPROVAL_KINDS), name="ck_approvals_kind"),
        sa.CheckConstraint(_in("status", APPROVAL_STATUSES), name="ck_approvals_status"),
        sa.CheckConstraint(
            "status NOT IN ('approved', 'rejected') OR "
            "(decided_by IS NOT NULL AND decided_at IS NOT NULL)",
            name="ck_approvals_decision_recorded",
        ),
        sa.CheckConstraint(
            "status <> 'pending' OR (decided_by IS NULL AND decided_at IS NULL)",
            name="ck_approvals_pending_undecided",
        ),
        sa.CheckConstraint(
            "decided_by IS NULL OR decided_by <> requested_by",
            name="ck_approvals_no_self_approval",
        ),
    )
    op.create_index("ix_approvals_status", "approvals", ["status"])

    roles = op.create_table(
        "agent_roles",
        sa.Column("id", sa.SmallInteger(), autoincrement=False, nullable=False),
        sa.Column("key", sa.Text(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("purpose_en", sa.Text(), nullable=False),
        sa.Column("purpose_ar", sa.Text(), nullable=False),
        _jsonb("allowed_tools", "[]"),
        _jsonb("permissions", "[]"),
        _jsonb("budget", "{}"),
        _jsonb("success_criteria", "[]"),
        sa.PrimaryKeyConstraint("id", name="pk_agent_roles"),
        sa.UniqueConstraint("key", name="uq_agent_roles_key"),
    )
    op.bulk_insert(
        roles,
        [
            {"id": i, "key": k, "name": n, "purpose_en": en, "purpose_ar": ar}
            for i, k, n, en, ar in AGENT_ROLES
        ],
    )


def downgrade() -> None:
    op.drop_table("agent_roles")
    op.drop_index("ix_approvals_status", table_name="approvals")
    op.drop_table("approvals")
    op.drop_index("ix_research_tasks_status", table_name="research_tasks")
    op.drop_index("ix_research_tasks_parent_id", table_name="research_tasks")
    op.drop_table("research_tasks")
    op.drop_index("uq_benchmark_runs_one_baseline", table_name="benchmark_runs")
    op.drop_index("ix_benchmark_runs_skill_version_id", table_name="benchmark_runs")
    op.drop_index("ix_benchmark_runs_benchmark_id", table_name="benchmark_runs")
    op.drop_table("benchmark_runs")
    op.drop_index("ix_benchmarks_domain", table_name="benchmarks")
    op.drop_table("benchmarks")
