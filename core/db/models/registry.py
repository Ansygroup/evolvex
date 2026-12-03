import uuid
from datetime import date, datetime
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Identity,
    Index,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from core.db.base import (
    EMBEDDING_DIMENSION,
    EMPTY_LIST,
    EMPTY_OBJECT,
    Base,
    created_at_column,
    uuid_pk_column,
)
from core.db.enums import KnowledgeType, LicenseStatus, SkillStatus, SourceKind, check_in

SKILL_ID_PATTERN = r"^[a-z0-9]+(-[a-z0-9]+)*(\.[a-z0-9]+(-[a-z0-9]+)*)+$"
SEMVER_PATTERN = r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(-[0-9A-Za-z.-]+)?$"


class Source(Base):
    __tablename__ = "sources"
    __table_args__ = (
        CheckConstraint(check_in("kind", SourceKind), name="kind"),
        CheckConstraint(check_in("license_status", LicenseStatus), name="license_status"),
    )

    id: Mapped[uuid.UUID] = uuid_pk_column()
    kind: Mapped[str] = mapped_column(Text, index=True)
    title: Mapped[str] = mapped_column(Text)
    uri: Mapped[str | None] = mapped_column(Text)
    author: Mapped[str | None] = mapped_column(Text)
    publisher: Mapped[str | None] = mapped_column(Text)
    published_at: Mapped[date | None] = mapped_column(Date)
    version_label: Mapped[str | None] = mapped_column(Text)
    usage_rights: Mapped[str | None] = mapped_column(Text)
    license_status: Mapped[str] = mapped_column(Text, server_default=LicenseStatus.UNREVIEWED.value)
    verified: Mapped[bool] = mapped_column(server_default=text("false"))
    content_sha256: Mapped[str | None] = mapped_column(Text)
    details: Mapped[dict[str, Any]] = mapped_column(server_default=EMPTY_OBJECT)
    created_at: Mapped[datetime] = created_at_column()


class KnowledgeItem(Base):
    __tablename__ = "knowledge_items"
    __table_args__ = (
        CheckConstraint(check_in("knowledge_type", KnowledgeType), name="knowledge_type"),
        CheckConstraint("confidence >= 0 AND confidence <= 1", name="confidence"),
    )

    id: Mapped[uuid.UUID] = uuid_pk_column()
    source_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("sources.id", ondelete="RESTRICT"), index=True
    )
    author: Mapped[str | None] = mapped_column(Text)
    published_at: Mapped[date | None] = mapped_column(Date)
    location: Mapped[str | None] = mapped_column(Text)
    knowledge_type: Mapped[str] = mapped_column(Text)
    content: Mapped[str] = mapped_column(Text)
    confidence: Mapped[float] = mapped_column(Float)
    rights: Mapped[str | None] = mapped_column(Text)
    relations: Mapped[list[Any]] = mapped_column(server_default=EMPTY_LIST)
    created_at: Mapped[datetime] = created_at_column()


class Embedding(Base):
    __tablename__ = "embeddings"
    __table_args__ = (
        UniqueConstraint("knowledge_item_id", "model"),
        Index(
            "ix_embeddings_vector_cosine",
            "vector",
            postgresql_using="hnsw",
            postgresql_ops={"vector": "vector_cosine_ops"},
        ),
    )

    id: Mapped[uuid.UUID] = uuid_pk_column()
    knowledge_item_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("knowledge_items.id", ondelete="CASCADE")
    )
    model: Mapped[str] = mapped_column(Text)
    vector: Mapped[list[float]] = mapped_column(Vector(EMBEDDING_DIMENSION))
    created_at: Mapped[datetime] = created_at_column()


class Skill(Base):
    __tablename__ = "skills"
    __table_args__ = (CheckConstraint(f"skill_id ~ '{SKILL_ID_PATTERN}'", name="skill_id"),)

    id: Mapped[uuid.UUID] = uuid_pk_column()
    skill_id: Mapped[str] = mapped_column(Text, unique=True)
    name: Mapped[str] = mapped_column(Text)
    domain: Mapped[str] = mapped_column(Text, index=True)
    created_at: Mapped[datetime] = created_at_column()


class SkillVersion(Base):
    __tablename__ = "skill_versions"
    __table_args__ = (
        UniqueConstraint("skill_id", "version"),
        CheckConstraint(check_in("status", SkillStatus), name="status"),
        CheckConstraint(f"version ~ '{SEMVER_PATTERN}'", name="version"),
        CheckConstraint("quality_score >= 0", name="quality_score"),
        Index(
            "uq_skill_versions_one_active",
            "skill_id",
            unique=True,
            postgresql_where=text("status = 'active'"),
        ),
    )

    id: Mapped[uuid.UUID] = uuid_pk_column()
    skill_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("skills.id", ondelete="RESTRICT"))
    version: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text, server_default=SkillStatus.DISCOVERED.value)
    description: Mapped[str | None] = mapped_column(Text)
    instructions: Mapped[str] = mapped_column(Text, server_default="SKILL.md")
    knowledge_refs: Mapped[list[Any]] = mapped_column(server_default=EMPTY_LIST)
    source_refs: Mapped[list[Any]] = mapped_column(server_default=EMPTY_LIST)
    assets: Mapped[list[Any]] = mapped_column(server_default=EMPTY_LIST)
    dependencies: Mapped[list[Any]] = mapped_column(server_default=EMPTY_LIST)
    tests: Mapped[list[Any]] = mapped_column(server_default=EMPTY_LIST)
    benchmarks: Mapped[list[Any]] = mapped_column(server_default=EMPTY_LIST)
    permissions: Mapped[list[Any]] = mapped_column(server_default=EMPTY_LIST)
    provenance: Mapped[dict[str, Any]] = mapped_column(
        server_default=text("""'{"verified": false, "license_status": "unreviewed"}'::jsonb""")
    )
    quality_score: Mapped[float] = mapped_column(Float, server_default=text("0"))
    last_evaluated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created_at_column()


class AuditLog(Base):
    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    occurred_at: Mapped[datetime] = created_at_column()
    actor: Mapped[str] = mapped_column(Text)
    action: Mapped[str] = mapped_column(Text)
    subject_type: Mapped[str | None] = mapped_column(Text)
    subject_id: Mapped[str | None] = mapped_column(Text)
    details: Mapped[dict[str, Any]] = mapped_column(server_default=EMPTY_OBJECT)
