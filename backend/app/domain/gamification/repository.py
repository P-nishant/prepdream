from __future__ import annotations

from abc import abstractmethod
from uuid import UUID

from app.core.interfaces.repository import Repository
from app.domain.gamification.entities import (
    Achievement,
    StreakLog,
    UserAchievement,
    XPLog,
)


class XPLogRepository(Repository[XPLog]):
    @abstractmethod
    async def get_total_xp(self, user_id: UUID) -> int: ...

    @abstractmethod
    async def get_by_user(
        self, user_id: UUID, limit: int = 50
    ) -> list[XPLog]: ...


class AchievementRepository(Repository[Achievement]):
    @abstractmethod
    async def get_by_key(self, key: str) -> Achievement | None: ...

    @abstractmethod
    async def get_all_active(self) -> list[Achievement]: ...


class UserAchievementRepository(Repository[UserAchievement]):
    @abstractmethod
    async def get_by_user(self, user_id: UUID) -> list[UserAchievement]: ...

    @abstractmethod
    async def has_achievement(
        self, user_id: UUID, achievement_id: UUID
    ) -> bool: ...


class StreakLogRepository(Repository[StreakLog]):
    @abstractmethod
    async def get_by_user_and_date(
        self, user_id: UUID, date: str
    ) -> StreakLog | None: ...
