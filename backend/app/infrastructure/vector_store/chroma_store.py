from __future__ import annotations

import asyncio
import logging

import chromadb

from app.core.interfaces.vector_store import VectorSearchResult, VectorStore

logger = logging.getLogger(__name__)


class ChromaVectorStore(VectorStore):
    """Vector store backed by ChromaDB (local persistent mode).

    All ChromaDB operations are synchronous, so they are offloaded to
    a thread pool to keep the async event loop responsive.
    """

    def __init__(self, persist_dir: str, collection_name: str) -> None:
        self._client = chromadb.PersistentClient(path=persist_dir)
        self._collection = self._client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )
        logger.info(
            "ChromaDB collection '%s' ready (%d documents)",
            collection_name,
            self._collection.count(),
        )

    async def add_documents(
        self,
        ids: list[str],
        embeddings: list[list[float]],
        documents: list[str],
        metadatas: list[dict],
    ) -> None:
        await asyncio.to_thread(
            self._collection.upsert,
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )

    async def search(
        self,
        query_embedding: list[float],
        top_k: int = 5,
        filters: dict | None = None,
    ) -> list[VectorSearchResult]:
        kwargs: dict = {
            "query_embeddings": [query_embedding],
            "n_results": top_k,
            "include": ["documents", "metadatas", "distances"],
        }
        if filters:
            kwargs["where"] = filters

        raw = await asyncio.to_thread(self._collection.query, **kwargs)

        results: list[VectorSearchResult] = []
        if raw["ids"] and raw["ids"][0]:
            for i, doc_id in enumerate(raw["ids"][0]):
                score = 1.0 - (raw["distances"][0][i] if raw["distances"] else 0)
                results.append(
                    VectorSearchResult(
                        id=doc_id,
                        score=score,
                        content=raw["documents"][0][i] if raw["documents"] else "",
                        metadata=raw["metadatas"][0][i] if raw["metadatas"] else {},
                    )
                )
        return results

    async def delete(self, ids: list[str]) -> None:
        await asyncio.to_thread(self._collection.delete, ids=ids)

    async def get_by_id(self, doc_id: str) -> VectorSearchResult | None:
        raw = await asyncio.to_thread(
            self._collection.get,
            ids=[doc_id],
            include=["documents", "metadatas"],
        )
        if not raw["ids"]:
            return None
        return VectorSearchResult(
            id=raw["ids"][0],
            score=1.0,
            content=raw["documents"][0] if raw["documents"] else "",
            metadata=raw["metadatas"][0] if raw["metadatas"] else {},
        )

    async def count(self) -> int:
        return await asyncio.to_thread(self._collection.count)
