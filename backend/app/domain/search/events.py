from __future__ import annotations

from dataclasses import dataclass, field
from uuid import UUID

from app.core.events.base import DomainEvent


@dataclass(frozen=True)
class SearchPerformed(DomainEvent):
    user_id: UUID = None  # type: ignore[assignment]
    query: str = ""
    results_count: int = 0
    subject_filter: str | None = None


@dataclass(frozen=True)
class DocumentsIndexed(DomainEvent):
    document_count: int = 0
    source: str = ""
    metadata: dict = field(default_factory=dict)
