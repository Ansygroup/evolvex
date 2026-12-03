"""Unified registry: sources, knowledge items, embeddings, skills, skill versions, audit log.

Revision ID: 0001
Revises:
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

EMBEDDING_DIMENSION = 384
SKILL_STATUSES = (
    "discovered",
    "researching",
    "candidate",
    "testing",
    "staging",
    "active",
    "deprecated",
    "quarantined",
)
SOURCE_KINDS = (
    "book",
    "paper",
    "github",
    "official_docs",
    "educational",
    "web",
    "dataset",
    "user",
)
LICENSE_STATUSES = ("unreviewed", "reviewed", "restricted", "rejected")
KNOWLEDGE_TYPES = ("concept", "method", "rule", "fact", "example")
SKILL_ID_PATTERN = r"^[a-z0-9]+(-[a-z0-9]+)*(\.[a-z0-9]+(-[a-z0-9]+)*)+$"
SEMVER_PATTERN = r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(-[0-9A-Za-z.-]+)?$"


def _in(column: str, values: Sequence[str]) -> str:
    return f"{column} IN ({', '.join(repr(value) for value in values)})"


def _uuid_pk() -> sa.Column[object]:
    return sa.Column(
        "id",
        postgresql.UUID(as_uuid=True),
        primary_key=True,
        server_default=sa.text("gen_random_uuid()"),
    )


def _created_at(name: str = "created_at") -> sa.Column[object]:
    return sa.Column(name, sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False)


def _jsonb(name: str, default: str) -> sa.Column[object]:
    return sa.Column(
        name, postgresql.JSONB(), server_default=sa.text(f"'{default}'::jsonb"), nullable=False
    )


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    op.create_table(
        "sources",
        _uuid_pk(),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("uri", sa.Text()),
        sa.Column("author", sa.Text()),
        sa.Column("publisher", sa.Text()),
        sa.Column("published_at", sa.Date()),
        sa.Column("version_label", sa.Text()),
        sa.Column("usage_rights", sa.Text()),
        sa.Column("license_status", sa.Text(), server_default="unreviewed", nullable=False),
        sa.Column("verified", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("content_sha256", sa.Text()),
        _jsonb("details", "{}"),
        _created_at(),
        sa.PrimaryKeyConstraint("id", name="pk_sources"),
        sa.CheckConstraint(_in("kind", SOURCE_KINDS), name="ck_sources_kind"),
        sa.CheckConstraint(
            _in("license_status", LICENSE_STATUSES), name="ck_sources_license_status"
        ),
    )
    op.create_index("ix_sources_kind", "sources", ["kind"])

    op.create_table(
        "knowledge_items",
        _uuid_pk(),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("author", sa.Text()),
        sa.Column("published_at", sa.Date()),
        sa.Column("location", sa.Text()),
        sa.Column("knowledge_type", sa.Text(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("rights", sa.Text()),
        _jsonb("relations", "[]"),
        _created_at(),
        sa.PrimaryKeyConstraint("id", name="pk_knowledge_items"),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["sources.id"],
            name="fk_knowledge_items_source_id_sources",
            ondelete="RESTRICT",
        ),
        sa.CheckConstraint(
            _in("knowledge_type", KNOWLEDGE_TYPES), name="ck_knowledge_items_knowledge_type"
        ),
        sa.CheckConstraint(
            "confidence >= 0 AND confidence <= 1", name="ck_knowledge_items_confidence"
        ),
    )
    op.create_index("ix_knowledge_items_source_id", "knowledge_items", ["source_id"])

    op.create_table(
        "embeddings",
        _uuid_pk(),
        sa.Column("knowledge_item_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("model", sa.Text(), nullable=False),
        sa.Column("vector", Vector(EMBEDDING_DIMENSION), nullable=False),
        _created_at(),
        sa.PrimaryKeyConstraint("id", name="pk_embeddings"),
        sa.ForeignKeyConstraint(
            ["knowledge_item_id"],
            ["knowledge_items.id"],
            name="fk_embeddings_knowledge_item_id_knowledge_items",
            ondelete="CASCADE",
        ),
        sa.UniqueConstraint("knowledge_item_id", "model", name="uq_embeddings_knowledge_item_id"),
    )
    op.create_index(
        "ix_embeddings_vector_cosine",
        "embeddings",
        ["vector"],
        postgresql_using="hnsw",
        postgresql_ops={"vector": "vector_cosine_ops"},
    )

    op.create_table(
        "skills",
        _uuid_pk(),
        sa.Column("skill_id", sa.Text(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("domain", sa.Text(), nullable=False),
        _created_at(),
        sa.PrimaryKeyConstraint("id", name="pk_skills"),
        sa.UniqueConstraint("skill_id", name="uq_skills_skill_id"),
        sa.CheckConstraint(f"skill_id ~ '{SKILL_ID_PATTERN}'", name="ck_skills_skill_id"),
    )
    op.create_index("ix_skills_domain", "skills", ["domain"])

    op.create_table(
        "skill_versions",
        _uuid_pk(),
        sa.Column("skill_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("version", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), server_default="discovered", nullable=False),
        sa.Column("instructions", sa.Text(), server_default="SKILL.md", nullable=False),
        _jsonb("knowledge_refs", "[]"),
        _jsonb("source_refs", "[]"),
        _jsonb("assets", "[]"),
        _jsonb("dependencies", "[]"),
        _jsonb("tests", "[]"),
        _jsonb("benchmarks", "[]"),
        _jsonb("permissions", "[]"),
        _jsonb("provenance", '{"verified": false, "license_status": "unreviewed"}'),
        sa.Column("quality_score", sa.Float(), server_default=sa.text("0"), nullable=False),
        sa.Column("last_evaluated_at", sa.DateTime(timezone=True)),
        _created_at(),
        sa.PrimaryKeyConstraint("id", name="pk_skill_versions"),
        sa.ForeignKeyConstraint(
            ["skill_id"],
            ["skills.id"],
            name="fk_skill_versions_skill_id_skills",
            ondelete="RESTRICT",
        ),
        sa.UniqueConstraint("skill_id", "version", name="uq_skill_versions_skill_id"),
        sa.CheckConstraint(_in("status", SKILL_STATUSES), name="ck_skill_versions_status"),
        sa.CheckConstraint(f"version ~ '{SEMVER_PATTERN}'", name="ck_skill_versions_version"),
        sa.CheckConstraint("quality_score >= 0", name="ck_skill_versions_quality_score"),
    )
    op.create_index(
        "uq_skill_versions_one_active",
        "skill_versions",
        ["skill_id"],
        unique=True,
        postgresql_where=sa.text("status = 'active'"),
    )

    op.create_table(
        "audit_log",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), nullable=False),
        _created_at("occurred_at"),
        sa.Column("actor", sa.Text(), nullable=False),
        sa.Column("action", sa.Text(), nullable=False),
        sa.Column("subject_type", sa.Text()),
        sa.Column("subject_id", sa.Text()),
        _jsonb("details", "{}"),
        sa.PrimaryKeyConstraint("id", name="pk_audit_log"),
    )
    op.execute(
        """
        CREATE FUNCTION evolvex_audit_log_append_only() RETURNS trigger
        LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'audit_log is append-only: % is not allowed', TG_OP
                USING ERRCODE = 'insufficient_privilege';
        END;
        $$
        """
    )
    op.execute(
        "CREATE TRIGGER audit_log_no_update_delete BEFORE UPDATE OR DELETE ON audit_log "
        "FOR EACH ROW EXECUTE FUNCTION evolvex_audit_log_append_only()"
    )
    op.execute(
        "CREATE TRIGGER audit_log_no_truncate BEFORE TRUNCATE ON audit_log "
        "FOR EACH STATEMENT EXECUTE FUNCTION evolvex_audit_log_append_only()"
    )


def downgrade() -> None:
    op.drop_table("audit_log")
    op.execute("DROP FUNCTION evolvex_audit_log_append_only()")
    op.drop_index("uq_skill_versions_one_active", table_name="skill_versions")
    op.drop_table("skill_versions")
    op.drop_index("ix_skills_domain", table_name="skills")
    op.drop_table("skills")
    op.drop_index("ix_embeddings_vector_cosine", table_name="embeddings")
    op.drop_table("embeddings")
    op.drop_index("ix_knowledge_items_source_id", table_name="knowledge_items")
    op.drop_table("knowledge_items")
    op.drop_index("ix_sources_kind", table_name="sources")
    op.drop_table("sources")
