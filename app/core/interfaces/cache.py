from __future__ import annotations

from abc import ABC, abstractmethod


class CacheService(ABC):
    """Abstraction over caching backends.

    Phase 1: in-memory dict-based cache.
    Phase 2: Redis with sorted sets for leaderboards.
    """

    @abstractmethod
    async def get(self, key: str) -> str | None: ...

    @abstractmethod
    async def set(
        self, key: str, value: str, ttl_seconds: int | None = None
    ) -> None: ...

    @abstractmethod
    async def delete(self, key: str) -> None: ...

    @abstractmethod
    async def exists(self, key: str) -> bool: ...

    @abstractmethod
    async def increment(self, key: str, amount: int = 1) -> int: ...

    @abstractmethod
    async def get_sorted_set_range(
        self,
        key: str,
        start: int = 0,
        end: int = -1,
        with_scores: bool = True,
    ) -> list[tuple[str, float]]: ...

    @abstractmethod
    async def add_to_sorted_set(
        self, key: str, member: str, score: float
    ) -> None: ...

    @abstractmethod
    async def increment_sorted_set_score(
        self, key: str, member: str, increment: float
    ) -> float:
        """Atomically increment a member's score in a sorted set (ZINCRBY)."""
        ...
