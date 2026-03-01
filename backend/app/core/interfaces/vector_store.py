from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class VectorSearchResult:
    """A single result from a vector similarity search."""

    id: str
    score: float
    content: str
    metadata: dict


class VectorStore(ABC):
    """Abstraction over vector databases.

    Phase 1: ChromaDB (local).
    Phase 2: Milvus / Pinecone / Qdrant.
    """

    @abstractmethod
    async def add_documents(
        self,
        ids: list[str],
        embeddings: list[list[float]],
        documents: list[str],
        metadatas: list[dict],
    ) -> None: ...

    @abstractmethod
    async def search(
        self,
        query_embedding: list[float],
        top_k: int = 5,
        filters: dict | None = None,
    ) -> list[VectorSearchResult]: ...

    @abstractmethod
    async def delete(self, ids: list[str]) -> None: ...

    @abstractmethod
    async def get_by_id(self, doc_id: str) -> VectorSearchResult | None: ...

    @abstractmethod
    async def count(self) -> int: ...
