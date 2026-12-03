import uuid
from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from core.db.enums import LicenseStatus, SourceKind


class SourceIngest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    kind: SourceKind
    title: str = Field(min_length=1, max_length=500)
    uri: str | None = Field(default=None, max_length=2000)
    author: str | None = Field(default=None, max_length=500)
    publisher: str | None = Field(default=None, max_length=500)
    published_at: date | None = None
    version_label: str | None = Field(default=None, max_length=100)
    usage_rights: str | None = Field(default=None, max_length=2000)
    content_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    details: dict[str, Any] = Field(default_factory=dict)
    requested_by: str = Field(min_length=1, max_length=100)


class SourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    kind: SourceKind
    title: str
    uri: str | None
    author: str | None
    publisher: str | None
    published_at: date | None
    version_label: str | None
    usage_rights: str | None
    license_status: LicenseStatus
    verified: bool
    content_sha256: str | None
    details: dict[str, Any]
    created_at: datetime


class SourcePage(BaseModel):
    items: list[SourceOut]
    total: int
    limit: int
    offset: int
