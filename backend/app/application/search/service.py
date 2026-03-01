from __future__ import annotations

import logging
from uuid import UUID

from app.core.events.bus import EventBus
from app.core.exceptions import RateLimitExceededError
from app.core.interfaces.cache import CacheService
from app.core.interfaces.embedding import EmbeddingService
from app.core.interfaces.llm import LLMService
from app.core.interfaces.vector_store import VectorStore
from app.application.dto.search import (
    ExplainRequest, ExplainResponse, SearchRequest, SearchResponse, SearchResultResponse,
)
from app.domain.search.events import SearchPerformed

logger = logging.getLogger(__name__)


class SearchService:
    """Orchestrates semantic search and LLM explanation.

    Depends only on abstract interfaces — swap local/cloud at container level.
    """

    def __init__(
        self,
        embedding: EmbeddingService,
        vector_store: VectorStore,
        llm: LLMService,
        cache: CacheService,
        event_bus: EventBus,
        llm_daily_limit: int = 5,
    ) -> None:
        self._embedding = embedding
        self._vector_store = vector_store
        self._llm = llm
        self._cache = cache
        self._event_bus = event_bus
        self._llm_daily_limit = llm_daily_limit

    async def search(self, user_id: UUID, req: SearchRequest) -> SearchResponse:
        query_embedding = await self._embedding.embed_text(req.query)

        filters: dict = {}
        if req.subject_id:
            filters["subject_id"] = req.subject_id
        if req.module_id:
            filters["module_id"] = req.module_id

        results = await self._vector_store.search(
            query_embedding=query_embedding, top_k=req.top_k,
            filters=filters if filters else None,
        )

        await self._event_bus.publish(SearchPerformed(
            user_id=user_id, query=req.query,
            results_count=len(results), subject_filter=req.subject_id,
        ))

        return SearchResponse(
            query=req.query,
            results=[SearchResultResponse(
                chunk_id=r.id, content=r.content, score=r.score, metadata=r.metadata,
            ) for r in results],
            total=len(results),
        )

    async def explain(self, user_id: UUID, req: ExplainRequest) -> ExplainResponse:
        rate_key = f"rate_limit:{user_id}:llm"
        current_raw = await self._cache.get(rate_key)
        current_count = int(current_raw) if current_raw else 0

        if current_count >= self._llm_daily_limit:
            raise RateLimitExceededError("LLM explanations")

        cache_key = f"explanation:{hash(req.query)}"
        cached = await self._cache.get(cache_key)
        if cached:
            return ExplainResponse(
                explanation=cached, model_used=self._llm.model_name, chunks_used=0,
            )

        context_parts: list[str] = []
        for cid in req.context_chunk_ids:
            doc = await self._vector_store.get_by_id(cid)
            if doc:
                context_parts.append(doc.content)

        if not context_parts:
            embedding = await self._embedding.embed_text(req.query)
            results = await self._vector_store.search(embedding, top_k=3)
            context_parts = [r.content for r in results]

        context = "\n\n---\n\n".join(context_parts)

        system_prompt = (
            "You are a study assistant. Answer the student's question using ONLY "
            "the provided context. Be concise (max 200 words). Use simple language. "
            "Include one example if relevant. If the context is insufficient, say so."
        )
        prompt = f"Context:\n{context}\n\nStudent Question: {req.query}"

        response = await self._llm.generate(prompt, system_prompt=system_prompt, max_tokens=512)

        await self._cache.set(rate_key, str(current_count + 1), ttl_seconds=86400)
        await self._cache.set(cache_key, response.content, ttl_seconds=604800)

        return ExplainResponse(
            explanation=response.content, model_used=response.model,
            chunks_used=len(context_parts),
        )

    async def index_chunks(self, chunks: list[dict]) -> int:
        ids = [str(c["id"]) for c in chunks]
        texts = [c["content"] for c in chunks]
        metadatas = [c.get("metadata", {}) for c in chunks]
        embeddings = await self._embedding.embed_batch(texts)
        await self._vector_store.add_documents(ids, embeddings, texts, metadatas)
        logger.info("Indexed %d chunks into vector store", len(chunks))
        return len(chunks)
