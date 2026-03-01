from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID, uuid4

from app.core.events.base import AggregateRoot
from app.core.types import XPSource
from app.domain.gamification.events import AchievementUnlocked, LeveledUp, XPAwarded
from app.domain.gamification.rules import calculate_level, get_xp_reward


class XPLog:
    """Immutable record of an XP transaction."""

    def __init__(
        self,
        id: UUID,
        user_id: UUID,
        xp_amount: int,
        source: XPSource,
        reference_id: UUID | None = None,
        created_at: datetime | None = None,
    ) -> None:
        self.id = id
        self.user_id = user_id
        self.xp_amount = xp_amount
        self.source = source
        self.reference_id = reference_id
        self.created_at = created_at or datetime.now(timezone.utc)

    @classmethod
    def create(
        cls,
        user_id: UUID,
        source: XPSource,
        reference_id: UUID | None = None,
        override_amount: int | None = None,
    ) -> XPLog:
        amount = override_amount if override_amount is not None else get_xp_reward(source)
        return cls(
            id=uuid4(),
            user_id=user_id,
            xp_amount=amount,
            source=source,
            reference_id=reference_id,
        )


class Achievement:
    def __init__(
        self,
        id: UUID,
        key: str,
        name: str,
        description: str,
        icon_url: str | None = None,
        condition_type: str = "",
        threshold: int = 0,
        xp_reward: int = 50,
    ) -> None:
        self.id = id
        self.key = key
        self.name = name
        self.description = description
        self.icon_url = icon_url
        self.condition_type = condition_type
        self.threshold = threshold
        self.xp_reward = xp_reward


class UserAchievement(AggregateRoot):
    def __init__(
        self,
        id: UUID,
        user_id: UUID,
        achievement_id: UUID,
        achievement_name: str = "",
        unlocked_at: datetime | None = None,
    ) -> None:
        super().__init__()
        self.id = id
        self.user_id = user_id
        self.achievement_id = achievement_id
        self.achievement_name = achievement_name
        self.unlocked_at = unlocked_at or datetime.now(timezone.utc)

    @classmethod
    def unlock(cls, user_id: UUID, achievement: Achievement) -> UserAchievement:
        ua = cls(
            id=uuid4(),
            user_id=user_id,
            achievement_id=achievement.id,
            achievement_name=achievement.name,
        )
        ua._record_event(
            AchievementUnlocked(
                user_id=user_id,
                achievement_id=achievement.id,
                achievement_name=achievement.name,
            )
        )
        return ua


class StreakLog:
    """Daily record of user activity for streak tracking."""

    def __init__(
        self,
        id: UUID,
        user_id: UUID,
        date: datetime,
        activity_count: int = 0,
        streak_frozen: bool = False,
    ) -> None:
        self.id = id
        self.user_id = user_id
        self.date = date
        self.activity_count = activity_count
        self.streak_frozen = streak_frozen

    @classmethod
    def create(cls, user_id: UUID, date: datetime) -> StreakLog:
        return cls(id=uuid4(), user_id=user_id, date=date, activity_count=1)
