import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from core.db import audit
from core.db.enums import LicenseStatus, SourceKind
from core.db.models import Source
from registries.sources.schemas import SourceIngest


class DuplicateSourceError(Exception):
    def __init__(self, existing_id: uuid.UUID) -> None:
        super().__init__("a source with this content_sha256 is already registered")
        self.existing_id = existing_id


def like_pattern(query: str) -> str:
    escaped = query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def ingest(session: Session, data: SourceIngest) -> Source:
    if data.content_sha256 is not None:
        existing = session.scalar(
            select(Source.id).where(Source.content_sha256 == data.content_sha256)
        )
        if existing is not None:
            raise DuplicateSourceError(existing)
    source = Source(
        **data.model_dump(exclude={"requested_by"}),
        license_status=LicenseStatus.UNREVIEWED.value,
        verified=False,
    )
    session.add(source)
    session.flush()
    audit.record(
        session,
        actor=data.requested_by,
        action="source.ingested",
        subject_type="source",
        subject_id=str(source.id),
        details={"kind": data.kind.value, "title": data.title},
    )
    session.commit()
    session.refresh(source)
    return source


def search(
    session: Session,
    *,
    query: str | None,
    kind: SourceKind | None,
    license_status: LicenseStatus | None,
    limit: int,
    offset: int,
) -> tuple[list[Source], int]:
    conditions = []
    if query:
        pattern = like_pattern(query)
        conditions.append(
            or_(
                Source.title.ilike(pattern, escape="\\"),
                Source.author.ilike(pattern, escape="\\"),
                Source.publisher.ilike(pattern, escape="\\"),
            )
        )
    if kind is not None:
        conditions.append(Source.kind == kind.value)
    if license_status is not None:
        conditions.append(Source.license_status == license_status.value)
    total = session.scalar(select(func.count()).select_from(Source).where(*conditions)) or 0
    rows = session.scalars(
        select(Source)
        .where(*conditions)
        .order_by(Source.created_at.desc(), Source.id)
        .limit(limit)
        .offset(offset)
    ).all()
    return list(rows), total
