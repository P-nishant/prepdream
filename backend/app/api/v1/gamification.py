from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends

from app.api.deps import get_gamification_service
from app.api.middleware.auth import get_current_user_id
from app.application.dto.gamification import (
    AchievementResponse,
    GamificationProfileResponse,
    LeaderboardResponse,
    XPLogResponse,
)
from app.application.gamification.service import GamificationService

router = APIRouter(prefix="/gamification", tags=["Gamification"])


@router.get("/profile", response_model=GamificationProfileResponse)
async def get_profile(
    user_id: UUID = Depends(get_current_user_id),
    service: GamificationService = Depends(get_gamification_service),
):
    return await service.get_profile(user_id)


@router.get("/xp-history", response_model=list[XPLogResponse])
async def get_xp_history(
    user_id: UUID = Depends(get_current_user_id),
    service: GamificationService = Depends(get_gamification_service),
):
    return await service.get_xp_history(user_id)


@router.get("/achievements", response_model=list[AchievementResponse])
async def get_achievements(
    user_id: UUID = Depends(get_current_user_id),
    service: GamificationService = Depends(get_gamification_service),
):
    return await service.get_achievements(user_id)


@router.get("/leaderboard", response_model=LeaderboardResponse)
async def get_leaderboard(
    user_id: UUID = Depends(get_current_user_id),
    service: GamificationService = Depends(get_gamification_service),
):
    return await service.get_leaderboard(user_id)
