"""Evolution cycles: job lifecycle and loop-guard limits, at most one active cycle.

Revision ID: 0004
Revises: 0003
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TASK_STATUSES = ("queued", "running", "done", "failed", "cancelled")


def upgrade() -> None:
    statuses = ", ".join(f"'{value}'" for value in TASK_STATUSES)
    op.create_table(
        "evolution_cycles",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("status", sa.Text(), server_default="queued", nullable=False),
        sa.Column("requested_by", sa.Text(), nullable=False),
        sa.Column("max_iterations", sa.Integer(), nullable=False),
        sa.Column("timeout_seconds", sa.Integer(), nullable=False),
        sa.Column("iterations_used", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column(
            "budget",
            postgresql.JSONB(),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column("result", postgresql.JSONB()),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
        sa.PrimaryKeyConstraint("id", name="pk_evolution_cycles"),
        sa.CheckConstraint(f"status IN ({statuses})", name="ck_evolution_cycles_status"),
        sa.CheckConstraint(
            "max_iterations BETWEEN 1 AND 50", name="ck_evolution_cycles_max_iterations"
        ),
        sa.CheckConstraint(
            "timeout_seconds BETWEEN 1 AND 3600", name="ck_evolution_cycles_timeout_seconds"
        ),
        sa.CheckConstraint(
            "iterations_used BETWEEN 0 AND max_iterations",
            name="ck_evolution_cycles_iterations_used",
        ),
    )
    op.create_index("ix_evolution_cycles_status", "evolution_cycles", ["status"])
    op.create_index(
        "uq_evolution_cycles_one_active",
        "evolution_cycles",
        [sa.text("(true)")],
        unique=True,
        postgresql_where=sa.text("status IN ('queued', 'running')"),
    )


def downgrade() -> None:
    op.drop_table("evolution_cycles")
