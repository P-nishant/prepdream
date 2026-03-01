from __future__ import annotations

import time
from collections import defaultdict
from dataclasses import dataclass, field

from app.core.interfaces.cache import CacheService


@dataclass
class _CacheEntry:
    value: str
    expires_at: float | None = None

    @property
    def is_expired(self) -> bool:
        if self.expires_at is None:
            return False
        return time.monotonic() > self.expires_at


class InMemoryCacheService(CacheService):
    """Dict-based cache for local development and testing.

    Provides the same interface as Redis so switching in Phase 2
    requires only changing the DI wiring.
    """

    def __init__(self) -> None:
        self._store: dict[str, _CacheEntry] = {}
        self._sorted_sets: dict[str, dict[str, float]] = defaultdict(dict)

    async def get(self, key: str) -> str | None:
        entry = self._store.get(key)
        if entry is None or entry.is_expired:
            self._store.pop(key, None)
            return None
        return entry.value

    async def set(
        self, key: str, value: str, ttl_seconds: int | None = None
    ) -> None:
        expires_at = (time.monotonic() + ttl_seconds) if ttl_seconds else None
        self._store[key] = _CacheEntry(value=value, expires_at=expires_at)

    async def delete(self, key: str) -> None:
        self._store.pop(key, None)

    async def exists(self, key: str) -> bool:
        return await self.get(key) is not None

    async def increment(self, key: str, amount: int = 1) -> int:
        current = await self.get(key)
        new_val = (int(current) if current else 0) + amount
        entry = self._store.get(key)
        expires_at = entry.expires_at if entry else None
        self._store[key] = _CacheEntry(value=str(new_val), expires_at=expires_at)
        return new_val

    async def get_sorted_set_range(
        self,
        key: str,
        start: int = 0,
        end: int = -1,
        with_scores: bool = True,
    ) -> list[tuple[str, float]]:
        ss = self._sorted_sets.get(key, {})
        sorted_items = sorted(ss.items(), key=lambda x: x[1], reverse=True)
        if end == -1:
            end = len(sorted_items)
        else:
            end = end + 1
        return sorted_items[start:end]

    async def add_to_sorted_set(
        self, key: str, member: str, score: float
    ) -> None:
        self._sorted_sets[key][member] = score

    async def increment_sorted_set_score(
        self, key: str, member: str, increment: float
    ) -> float:
        current = self._sorted_sets[key].get(member, 0.0)
        new_score = current + increment
        self._sorted_sets[key][member] = new_score
        return new_score
