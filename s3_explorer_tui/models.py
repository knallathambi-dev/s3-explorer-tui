from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass(slots=True)
class Profile:
    name: str
    url: str
    region: str
    access_key: str
    secret_key: str
    verify_tls: bool = False
    addressing_style: str = "path"


@dataclass(slots=True)
class BucketItem:
    name: str
    created_at: datetime | None = None


@dataclass(slots=True)
class ObjectItem:
    key: str
    size: int
    last_modified: datetime | None = None
    etag: str | None = None
    storage_class: str | None = None


@dataclass(slots=True)
class ObjectDetails:
    bucket: str
    key: str
    size: int
    content_type: str | None = None
    etag: str | None = None
    last_modified: datetime | None = None
    storage_class: str | None = None
    metadata: dict[str, str] = field(default_factory=dict)
