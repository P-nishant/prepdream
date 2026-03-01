from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class GamificationProfileResponse(BaseModel):
    user_id: UUID
    total_xp: int
    level: int
    current_streak: int
    longest_streak: int
    xp_to_next_level: int
    achievements_count: int


class XPLogResponse(BaseModel):
    id: UUID
    xp_amount: int
    source: str
    reference_id: UUID | None
    created_at: datetime

    model_config = {"from_attributes": True}


class AchievementResponse(BaseModel):
    id: UUID
    key: str
    name: str
    description: str
    icon_url: str | None
    is_unlocked: bool = False
    unlocked_at: datetime | None = None

    model_config = {"from_attributes": True}


class LeaderboardEntry(BaseModel):
    rank: int
    user_id: UUID
    display_name: str
    total_xp: int
    level: int


class LeaderboardResponse(BaseModel):
    entries: list[LeaderboardEntry]
    user_rank: int | None = None
