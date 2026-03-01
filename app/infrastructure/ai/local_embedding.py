from __future__ import annotations

import asyncio
import logging
from functools import lru_cache

from app.core.interfaces.embedding import EmbeddingService

logger = logging.getLogger(__name__)


class LocalEmbeddingService(EmbeddingService):
    """Embedding service backed by a local sentence-transformers model.

    The model is loaded lazily on first use and kept in memory.
    All inference is offloaded to a thread so the async event loop stays free.
    """

    def __init__(self, model_name: str, dimension: int) -> None:
        self._model_name = model_name
        self._dimension = dimension
        self._model = None

    def _get_model(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            logger.info("Loading embedding model: %s", self._model_name)
            self._model = SentenceTransformer(self._model_name)
            logger.info("Embedding model loaded successfully")
        return self._model

    async def embed_text(self, text: str) -> list[float]:
        result = await asyncio.to_thread(self._sync_embed, [text])
        return result[0]

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        return await asyncio.to_thread(self._sync_embed, texts)

    def _sync_embed(self, texts: list[str]) -> list[list[float]]:
        model = self._get_model()
        embeddings = model.encode(texts, normalize_embeddings=True)
        return [emb.tolist() for emb in embeddings]

    @property
    def dimension(self) -> int:
        return self._dimension

    @property
    def model_name(self) -> str:
        return self._model_name
