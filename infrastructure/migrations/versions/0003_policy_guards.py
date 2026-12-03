"""Policy guards: approval actor kinds, single-use promotions, skill state machine trigger.

Revision ID: 0003
Revises: 0002
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ACTOR_KINDS = ("agent", "human", "approval_system")
INITIAL_STATES = ("discovered", "researching", "candidate")
TRANSITIONS = (
    "active>deprecated",
    "active>quarantined",
    "candidate>quarantined",
    "candidate>researching",
    "candidate>testing",
    "deprecated>quarantined",
    "discovered>quarantined",
    "discovered>researching",
    "quarantined>testing",
    "researching>candidate",
    "researching>discovered",
    "researching>quarantined",
    "staging>active",
    "staging>quarantined",
    "staging>testing",
    "testing>candidate",
    "testing>quarantined",
    "testing>staging",
)


def _list(values: Sequence[str]) -> str:
    return ", ".join(f"'{value}'" for value in values)


def upgrade() -> None:
    op.add_column(
        "approvals",
        sa.Column("requested_by_kind", sa.Text(), server_default="human", nullable=False),
    )
    op.alter_column("approvals", "requested_by_kind", server_default=None)
    op.add_column("approvals", sa.Column("decided_by_kind", sa.Text()))
    op.add_column("approvals", sa.Column("consumed_at", sa.DateTime(timezone=True)))
    op.execute(
        "UPDATE approvals SET decided_by_kind = 'human' WHERE status IN ('approved', 'rejected')"
    )
    op.create_check_constraint(
        op.f("ck_approvals_requested_by_kind"),
        "approvals",
        f"requested_by_kind IN ({_list(ACTOR_KINDS)})",
    )
    op.create_check_constraint(
        op.f("ck_approvals_human_decides"),
        "approvals",
        "status NOT IN ('approved', 'rejected') OR decided_by_kind = 'human'",
    )
    op.create_check_constraint(
        op.f("ck_approvals_pending_no_decider_kind"),
        "approvals",
        "status <> 'pending' OR decided_by_kind IS NULL",
    )
    op.create_check_constraint(
        op.f("ck_approvals_consumed_only_approved_promotion"),
        "approvals",
        "consumed_at IS NULL OR (status = 'approved' AND kind = 'promotion')",
    )
    op.execute(
        f"""
        CREATE FUNCTION evolvex_skill_version_guard() RETURNS trigger
        LANGUAGE plpgsql AS $$
        DECLARE
            used uuid;
        BEGIN
            IF TG_OP = 'INSERT' THEN
                IF NEW.status NOT IN ({_list(INITIAL_STATES)}) THEN
                    RAISE EXCEPTION 'a skill version cannot start as %', NEW.status
                        USING ERRCODE = 'check_violation';
                END IF;
                RETURN NEW;
            END IF;
            IF NEW.status = OLD.status THEN
                RETURN NEW;
            END IF;
            IF OLD.status || '>' || NEW.status NOT IN ({_list(TRANSITIONS)}) THEN
                RAISE EXCEPTION '% -> % is not an allowed transition', OLD.status, NEW.status
                    USING ERRCODE = 'check_violation';
            END IF;
            IF NEW.status = 'active' THEN
                UPDATE approvals SET consumed_at = now()
                WHERE id = (
                    SELECT id FROM approvals
                    WHERE kind = 'promotion' AND status = 'approved'
                        AND decided_by_kind = 'human' AND consumed_at IS NULL
                        AND subject_type = 'skill_version' AND subject_id = NEW.id::text
                    ORDER BY decided_at
                    LIMIT 1
                    FOR UPDATE
                )
                RETURNING id INTO used;
                IF used IS NULL THEN
                    RAISE EXCEPTION 'activation needs an approved, unused promotion approval'
                        USING ERRCODE = 'insufficient_privilege';
                END IF;
            END IF;
            RETURN NEW;
        END;
        $$
        """
    )
    op.execute(
        "CREATE TRIGGER skill_versions_state_machine BEFORE INSERT OR UPDATE OF status "
        "ON skill_versions FOR EACH ROW EXECUTE FUNCTION evolvex_skill_version_guard()"
    )
    op.execute(
        """
        CREATE FUNCTION evolvex_approvals_guard() RETURNS trigger
        LANGUAGE plpgsql AS $$
        BEGIN
            IF TG_OP = 'DELETE' THEN
                RAISE EXCEPTION 'approvals cannot be deleted'
                    USING ERRCODE = 'insufficient_privilege';
            END IF;
            IF (NEW.kind, NEW.subject_type, NEW.subject_id, NEW.payload, NEW.requested_by,
                NEW.requested_by_kind, NEW.created_at)
                IS DISTINCT FROM
               (OLD.kind, OLD.subject_type, OLD.subject_id, OLD.payload, OLD.requested_by,
                OLD.requested_by_kind, OLD.created_at) THEN
                RAISE EXCEPTION 'an approval request cannot be rewritten'
                    USING ERRCODE = 'insufficient_privilege';
            END IF;
            IF OLD.status <> 'pending' AND
               (NEW.status, NEW.decided_by, NEW.decided_by_kind, NEW.decided_at, NEW.reason)
                IS DISTINCT FROM
               (OLD.status, OLD.decided_by, OLD.decided_by_kind, OLD.decided_at, OLD.reason) THEN
                RAISE EXCEPTION 'a decided approval cannot be changed'
                    USING ERRCODE = 'insufficient_privilege';
            END IF;
            IF OLD.consumed_at IS NOT NULL AND NEW.consumed_at IS DISTINCT FROM OLD.consumed_at THEN
                RAISE EXCEPTION 'a used promotion approval cannot be reused'
                    USING ERRCODE = 'insufficient_privilege';
            END IF;
            RETURN NEW;
        END;
        $$
        """
    )
    op.execute(
        "CREATE TRIGGER approvals_immutable BEFORE UPDATE OR DELETE ON approvals "
        "FOR EACH ROW EXECUTE FUNCTION evolvex_approvals_guard()"
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER approvals_immutable ON approvals")
    op.execute("DROP FUNCTION evolvex_approvals_guard()")
    op.execute("DROP TRIGGER skill_versions_state_machine ON skill_versions")
    op.execute("DROP FUNCTION evolvex_skill_version_guard()")
    op.drop_constraint("ck_approvals_consumed_only_approved_promotion", "approvals")
    op.drop_constraint("ck_approvals_pending_no_decider_kind", "approvals")
    op.drop_constraint("ck_approvals_human_decides", "approvals")
    op.drop_constraint("ck_approvals_requested_by_kind", "approvals")
    op.drop_column("approvals", "consumed_at")
    op.drop_column("approvals", "decided_by_kind")
    op.drop_column("approvals", "requested_by_kind")
