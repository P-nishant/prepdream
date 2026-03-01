from __future__ import annotations

from datetime import date, datetime, timezone
from uuid import UUID, uuid4

from app.core.events.base import AggregateRoot
from app.domain.gamification.events import LeveledUp
from app.domain.user.events import (
    StreakBroken,
    StreakFreezeUsed,
    StreakUpdated,
    UserProfileUpdated,
    UserRegistered,
)
from app.domain.user.value_objects import DisplayName, Email


class User(AggregateRoot):
    """Core user aggregate.  Owns identity, authentication data,
    and streak / XP state that the gamification layer reads."""

    def __init__(
        self,
        id: UUID,
        email: Email,
        password_hash: str,
        display_name: DisplayName,
        avatar_url: str | None = None,
        total_xp: int = 0,
        level: int = 1,
        current_streak: int = 0,
        longest_streak: int = 0,
        streak_freeze_available: bool = True,
        last_active_date: date | None = None,
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
    ) -> None:
        super().__init__()
        self.id = id
        self.email = email
        self.password_hash = password_hash
        self.display_name = display_name
        self.avatar_url = avatar_url
        self.total_xp = total_xp
        self.level = level
        self.current_streak = current_streak
        self.longest_streak = longest_streak
        self.streak_freeze_available = streak_freeze_available
        self.last_active_date = last_active_date
        self.created_at = created_at or datetime.now(timezone.utc)
        self.updated_at = updated_at or datetime.now(timezone.utc)

    @classmethod
    def create(
        cls,
        email: str,
        password_hash: str,
        display_name: str,
    ) -> User:
        user = cls(
            id=uuid4(),
            email=Email(email),
            password_hash=password_hash,
            display_name=DisplayName(display_name),
        )
        user._record_event(UserRegistered(user_id=user.id, email=email))
        return user

    # --- Streak logic -------------------------------------------------

    def record_activity(self, today: date | None = None) -> None:
        today = today or date.today()

        if self.last_active_date == today:
            return

        if self.last_active_date is not None:
            gap = (today - self.last_active_date).days

            if gap == 1:
                self.current_streak += 1
                self._record_event(
                    StreakUpdated(user_id=self.id, new_streak=self.current_streak)
                )
            elif gap == 2 and self.streak_freeze_available:
                self.streak_freeze_available = False
                self.current_streak += 1
                self._record_event(
                    StreakFreezeUsed(
                        user_id=self.id, streak_preserved=self.current_streak
                    )
                )
            elif gap > 1:
                previous = self.current_streak
                self.current_streak = 1
                self._record_event(
                    StreakBroken(user_id=self.id, previous_streak=previous)
                )
        else:
            self.current_streak = 1
            self._record_event(
                StreakUpdated(user_id=self.id, new_streak=1)
            )

        if self.current_streak > self.longest_streak:
            self.longest_streak = self.current_streak

        self.last_active_date = today
        self.updated_at = datetime.now(timezone.utc)

    # --- XP / Level ---------------------------------------------------

    def award_xp(self, amount: int) -> int:
        """Add XP and recalculate level. Returns the new level."""
        old_level = self.level
        self.total_xp += amount
        new_level = self._calculate_level()
        self.level = new_level
        self.updated_at = datetime.now(timezone.utc)
        if new_level > old_level:
            self._record_event(
                LeveledUp(user_id=self.id, old_level=old_level, new_level=new_level)
            )
        return new_level

    @staticmethod
    def xp_required_for_level(level: int) -> int:
        return int(100 * (level ** 1.5))

    def _calculate_level(self) -> int:
        level = 1
        while self.total_xp >= self.xp_required_for_level(level + 1):
            level += 1
        return level

    # --- Profile updates ----------------------------------------------

    def update_profile(
        self,
        display_name: str | None = None,
        avatar_url: str | None = None,
    ) -> None:
        if display_name is not None:
            self.display_name = DisplayName(display_name)
        if avatar_url is not None:
            self.avatar_url = avatar_url
        self.updated_at = datetime.now(timezone.utc)
        self._record_event(UserProfileUpdated(user_id=self.id))
