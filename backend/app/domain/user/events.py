from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from app.core.events.base import DomainEvent


@dataclass(frozen=True)
class UserRegistered(DomainEvent):
    user_id: UUID = None  # type: ignore[assignment]
    email: str = ""


@dataclass(frozen=True)
class UserLoggedIn(DomainEvent):
    user_id: UUID = None  # type: ignore[assignment]


@dataclass(frozen=True)
class UserProfileUpdated(DomainEvent):
    user_id: UUID = None  # type: ignore[assignment]


@dataclass(frozen=True)
class StreakUpdated(DomainEvent):
    user_id: UUID = None  # type: ignore[assignment]
    new_streak: int = 0


@dataclass(frozen=True)
class StreakBroken(DomainEvent):
    user_id: UUID = None  # type: ignore[assignment]
    previous_streak: int = 0


@dataclass(frozen=True)
class StreakFreezeUsed(DomainEvent):
    user_id: UUID = None  # type: ignore[assignment]
    streak_preserved: int = 0
