from __future__ import annotations

import redis.asyncio as aioredis

from app.core.interfaces.cache import CacheService


class RedisCacheService(CacheService):
    """Production cache backed by Redis.

    Drop-in replacement for ``InMemoryCacheService``.
    Supports sorted sets natively for leaderboards.
    """

    def __init__(self, redis_url: str) -> None:
        self._redis = aioredis.from_url(redis_url, decode_responses=True)

    async def get(self, key: str) -> str | None:
        return await self._redis.get(key)

    async def set(
        self, key: str, value: str, ttl_seconds: int | None = None
    ) -> None:
        if ttl_seconds:
            await self._redis.setex(key, ttl_seconds, value)
        else:
            await self._redis.set(key, value)

    async def delete(self, key: str) -> None:
        await self._redis.delete(key)

    async def exists(self, key: str) -> bool:
        return bool(await self._redis.exists(key))

    async def increment(self, key: str, amount: int = 1) -> int:
        return await self._redis.incrby(key, amount)

    async def get_sorted_set_range(
        self,
        key: str,
        start: int = 0,
        end: int = -1,
        with_scores: bool = True,
    ) -> list[tuple[str, float]]:
        result = await self._redis.zrevrange(key, start, end, withscores=with_scores)
        return [(member, score) for member, score in result]

    async def add_to_sorted_set(
        self, key: str, member: str, score: float
    ) -> None:
        await self._redis.zadd(key, {member: score})

    async def increment_sorted_set_score(
        self, key: str, member: str, increment: float
    ) -> float:
        return await self._redis.zincrby(key, increment, member)

    async def close(self) -> None:
        await self._redis.close()
