from __future__ import annotations

import logging
from uuid import UUID

from app.core.events.bus import EventBus
from app.core.exceptions import EntityNotFoundError
from app.core.interfaces.cache import CacheService
from app.application.dto.gamification import (
    AchievementResponse, GamificationProfileResponse,
    LeaderboardEntry, LeaderboardResponse, XPLogResponse,
)
from app.application.interfaces.unit_of_work import AbstractUnitOfWork
from app.domain.user.entities import User

logger = logging.getLogger(__name__)


class GamificationService:
    def __init__(
        self,
        uow: AbstractUnitOfWork,
        event_bus: EventBus,
        cache: CacheService,
    ) -> None:
        self._uow = uow
        self._event_bus = event_bus
        self._cache = cache

    async def get_profile(self, user_id: UUID) -> GamificationProfileResponse:
        async with self._uow:
            user = await self._uow.users.get_by_id(user_id)
            if user is None:
                raise EntityNotFoundError("User", str(user_id))
            achievements = await self._uow.user_achievements.get_by_user(user_id)
            xp_to_next = User.xp_required_for_level(user.level + 1) - user.total_xp
            return GamificationProfileResponse(
                user_id=user.id, total_xp=user.total_xp, level=user.level,
                current_streak=user.current_streak, longest_streak=user.longest_streak,
                xp_to_next_level=max(0, xp_to_next),
                achievements_count=len(achievements),
            )

    async def get_xp_history(self, user_id: UUID, limit: int = 50) -> list[XPLogResponse]:
        async with self._uow:
            logs = await self._uow.xp_logs.get_by_user(user_id, limit=limit)
            return [XPLogResponse(
                id=log.id, xp_amount=log.xp_amount, source=log.source.value,
                reference_id=log.reference_id, created_at=log.created_at,
            ) for log in logs]

    async def get_achievements(self, user_id: UUID) -> list[AchievementResponse]:
        async with self._uow:
            all_achievements = await self._uow.achievements.get_all_active()
            user_achievements = await self._uow.user_achievements.get_by_user(user_id)
            unlocked_ids = {ua.achievement_id for ua in user_achievements}
            unlocked_map = {ua.achievement_id: ua.unlocked_at for ua in user_achievements}
            return [AchievementResponse(
                id=a.id, key=a.key, name=a.name, description=a.description,
                icon_url=a.icon_url, is_unlocked=a.id in unlocked_ids,
                unlocked_at=unlocked_map.get(a.id),
            ) for a in all_achievements]

    async def get_leaderboard(self, user_id: UUID | None = None, top_n: int = 10) -> LeaderboardResponse:
        entries_raw = await self._cache.get_sorted_set_range("leaderboard:global", 0, top_n - 1)
        entries: list[LeaderboardEntry] = []
        for rank, (member_id, score) in enumerate(entries_raw, start=1):
            uid = UUID(member_id)
            display_name, level = "Unknown", 1
            async with self._uow:
                user = await self._uow.users.get_by_id(uid)
                if user:
                    display_name, level = str(user.display_name), user.level
            entries.append(LeaderboardEntry(
                rank=rank, user_id=uid, display_name=display_name,
                total_xp=int(score), level=level,
            ))

        user_rank = None
        if user_id:
            for e in entries:
                if e.user_id == user_id:
                    user_rank = e.rank
                    break
        return LeaderboardResponse(entries=entries, user_rank=user_rank)
