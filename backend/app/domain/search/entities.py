from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SearchQuery:
    """Represents a user's search request with optional filters."""

    text: str
    subject_id: str | None = None
    module_id: str | None = None
    top_k: int = 5


@dataclass(frozen=True)
class SearchResultItem:
    """A single search result returned to the application layer."""

    chunk_id: str
    content: str
    score: float
    metadata: dict
