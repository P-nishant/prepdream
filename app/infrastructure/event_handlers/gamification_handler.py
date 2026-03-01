"""Event handlers that react to domain events and update gamification state."""

from __future__ import annotations

import logging
from uuid import UUID

from app.core.interfaces.cache import CacheService
from app.core.types import XPSource
from app.domain.gamification.rules import get_xp_reward
from app.domain.learning.events import ChunkCompleted, ModuleCompleted, QuizAttempted, ReviewCompleted
from app.domain.user.events import StreakUpdated

logger = logging.getLogger(__name__)

LEADERBOARD_KEY = "leaderboard:global"


class GamificationEventHandler:
    """Listens to learning/user events and updates the leaderboard cache."""

    def __init__(self, cache: CacheService) -> None:
        self._cache = cache

    async def on_chunk_completed(self, event: ChunkCompleted) -> None:
        xp = get_xp_reward(XPSource.CHUNK_COMPLETION)
        await self._increment_leaderboard(event.user_id, xp)

    async def on_quiz_attempted(self, event: QuizAttempted) -> None:
        if event.is_correct:
            xp = get_xp_reward(XPSource.QUIZ)
            await self._increment_leaderboard(event.user_id, xp)

    async def on_module_completed(self, event: ModuleCompleted) -> None:
        xp = get_xp_reward(XPSource.MODULE_COMPLETION)
        await self._increment_leaderboard(event.user_id, xp)

    async def on_streak_updated(self, event: StreakUpdated) -> None:
        xp = get_xp_reward(XPSource.STREAK)
        await self._increment_leaderboard(event.user_id, xp)

    async def on_review_completed(self, event: ReviewCompleted) -> None:
        if event.quality >= 3:
            await self._increment_leaderboard(event.user_id, 5)

    async def _increment_leaderboard(self, user_id: UUID, xp: int) -> None:
        await self._cache.increment_sorted_set_score(
            LEADERBOARD_KEY, str(user_id), float(xp)
        )
