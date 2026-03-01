from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from app.core.events.base import DomainEvent
from app.core.types import XPSource


@dataclass(frozen=True)
class XPAwarded(DomainEvent):
    user_id: UUID = None  # type: ignore[assignment]
    amount: int = 0
    source: XPSource = XPSource.BONUS
    reference_id: UUID | None = None


@dataclass(frozen=True)
class LeveledUp(DomainEvent):
    user_id: UUID = None  # type: ignore[assignment]
    old_level: int = 0
    new_level: int = 0


@dataclass(frozen=True)
class AchievementUnlocked(DomainEvent):
    user_id: UUID = None  # type: ignore[assignment]
    achievement_id: UUID = None  # type: ignore[assignment]
    achievement_name: str = ""
