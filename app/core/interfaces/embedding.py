from __future__ import annotations

from abc import ABC, abstractmethod


class EmbeddingService(ABC):
    """Abstraction over text embedding models.

    Phase 1 uses a local sentence-transformers model.
    Phase 2 can swap to a cloud API (OpenAI, Cohere) by implementing
    this interface — zero changes to domain or application code.
    """

    @abstractmethod
    async def embed_text(self, text: str) -> list[float]: ...

    @abstractmethod
    async def embed_batch(self, texts: list[str]) -> list[list[float]]: ...

    @property
    @abstractmethod
    def dimension(self) -> int:
        """Dimensionality of the embedding vector."""
        ...

    @property
    @abstractmethod
    def model_name(self) -> str: ...
