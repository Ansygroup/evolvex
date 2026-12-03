from fastapi import APIRouter, HTTPException

from apps.api.deps import Limit, Offset, SearchText, SessionDep
from core.db.enums import LicenseStatus, SourceKind
from registries.sources import service
from registries.sources.schemas import SourceIngest, SourceOut, SourcePage

router = APIRouter(prefix="/sources", tags=["sources"])


@router.post("/ingest", response_model=SourceOut, status_code=201)
def ingest(data: SourceIngest, session: SessionDep) -> SourceOut:
    try:
        source = service.ingest(session, data)
    except service.DuplicateSourceError as error:
        raise HTTPException(
            status_code=409,
            detail={"message": str(error), "existing_id": str(error.existing_id)},
        ) from None
    return SourceOut.model_validate(source)


@router.get("/search", response_model=SourcePage)
def search(
    session: SessionDep,
    q: SearchText = None,
    kind: SourceKind | None = None,
    license_status: LicenseStatus | None = None,
    limit: Limit = 20,
    offset: Offset = 0,
) -> SourcePage:
    rows, total = service.search(
        session, query=q, kind=kind, license_status=license_status, limit=limit, offset=offset
    )
    return SourcePage(
        items=[SourceOut.model_validate(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )
