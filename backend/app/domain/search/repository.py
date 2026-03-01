from __future__ import annotations

from abc import ABC, abstractmethod

from app.domain.search.entities import SearchQuery, SearchResultItem


class SearchRepository(ABC):
    """Port for semantic search operations.

    Implemented by the vector-store infrastructure layer.
    Decouples domain search logic from ChromaDB / FAISS / Pinecone.
    """

    @abstractmethod
    async def index_chunks(
        self,
        chunk_ids: list[str],
        contents: list[str],
        metadatas: list[dict],
    ) -> None: ...

    @abstractmethod
    async def search(self, query: SearchQuery) -> list[SearchResultItem]: ...

    @abstractmethod
    async def delete_chunks(self, chunk_ids: list[str]) -> None: ...

    @abstractmethod
    async def total_indexed(self) -> int: ...
