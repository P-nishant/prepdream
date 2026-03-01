from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.types import XPSource
from app.domain.gamification.entities import (
    Achievement,
    StreakLog,
    UserAchievement,
    XPLog,
)
from app.domain.gamification.repository import (
    AchievementRepository,
    StreakLogRepository,
    UserAchievementRepository,
    XPLogRepository,
)
from app.infrastructure.database.models.gamification import (
    AchievementModel,
    StreakLogModel,
    UserAchievementModel,
    XPLogModel,
)


# ── XP Log ───────────────────────────────────────────────────────


class SqlAlchemyXPLogRepository(XPLogRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def get_by_id(self, entity_id: UUID) -> XPLog | None:
        m = await self._s.get(XPLogModel, entity_id)
        return self._to_entity(m) if m else None

    async def get_total_xp(self, user_id: UUID) -> int:
        stmt = (
            select(func.coalesce(func.sum(XPLogModel.xp_amount), 0))
            .where(XPLogModel.user_id == user_id)
        )
        result = await self._s.execute(stmt)
        return result.scalar_one()

    async def get_by_user(self, user_id: UUID, limit: int = 50) -> list[XPLog]:
        stmt = (
            select(XPLogModel)
            .where(XPLogModel.user_id == user_id)
            .order_by(XPLogModel.created_at.desc())
            .limit(limit)
        )
        result = await self._s.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()]

    async def add(self, entity: XPLog) -> XPLog:
        self._s.add(self._to_model(entity))
        await self._s.flush()
        return entity

    async def update(self, entity: XPLog) -> XPLog:
        raise NotImplementedError("XP logs are immutable")

    async def delete(self, entity_id: UUID) -> None:
        m = await self._s.get(XPLogModel, entity_id)
        if m:
            await self._s.delete(m)
            await self._s.flush()

    async def list_all(self, limit: int = 100, offset: int = 0) -> list[XPLog]:
        stmt = select(XPLogModel).limit(limit).offset(offset)
        result = await self._s.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()]

    @staticmethod
    def _to_entity(m: XPLogModel) -> XPLog:
        return XPLog(
            id=m.id, user_id=m.user_id, xp_amount=m.xp_amount,
            source=XPSource(m.source), reference_id=m.reference_id,
            created_at=m.created_at,
        )

    @staticmethod
    def _to_model(e: XPLog) -> XPLogModel:
        return XPLogModel(
            id=e.id, user_id=e.user_id, xp_amount=e.xp_amount,
            source=e.source.value, reference_id=e.reference_id,
            created_at=e.created_at,
        )


# ── Achievement ──────────────────────────────────────────────────


class SqlAlchemyAchievementRepository(AchievementRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def get_by_id(self, entity_id: UUID) -> Achievement | None:
        m = await self._s.get(AchievementModel, entity_id)
        return self._to_entity(m) if m else None

    async def get_by_key(self, key: str) -> Achievement | None:
        stmt = select(AchievementModel).where(AchievementModel.key == key)
        result = await self._s.execute(stmt)
        m = result.scalar_one_or_none()
        return self._to_entity(m) if m else None

    async def get_all_active(self) -> list[Achievement]:
        stmt = select(AchievementModel)
        result = await self._s.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()]

    async def add(self, entity: Achievement) -> Achievement:
        self._s.add(self._to_model(entity))
        await self._s.flush()
        return entity

    async def update(self, entity: Achievement) -> Achievement:
        m = await self._s.get(AchievementModel, entity.id)
        if m is None:
            raise ValueError(f"Achievement {entity.id} not found")
        m.name = entity.name
        m.description = entity.description
        m.icon_url = entity.icon_url
        m.condition_type = entity.condition_type
        m.threshold = entity.threshold
        m.xp_reward = entity.xp_reward
        await self._s.flush()
        return entity

    async def delete(self, entity_id: UUID) -> None:
        m = await self._s.get(AchievementModel, entity_id)
        if m:
            await self._s.delete(m)
            await self._s.flush()

    async def list_all(self, limit: int = 100, offset: int = 0) -> list[Achievement]:
        stmt = select(AchievementModel).limit(limit).offset(offset)
        result = await self._s.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()]

    @staticmethod
    def _to_entity(m: AchievementModel) -> Achievement:
        return Achievement(
            id=m.id, key=m.key, name=m.name, description=m.description,
            icon_url=m.icon_url, condition_type=m.condition_type,
            threshold=m.threshold, xp_reward=m.xp_reward,
        )

    @staticmethod
    def _to_model(e: Achievement) -> AchievementModel:
        return AchievementModel(
            id=e.id, key=e.key, name=e.name, description=e.description,
            icon_url=e.icon_url, condition_type=e.condition_type,
            threshold=e.threshold, xp_reward=e.xp_reward,
        )


# ── User Achievement ────────────────────────────────────────────


class SqlAlchemyUserAchievementRepository(UserAchievementRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def get_by_id(self, entity_id: UUID) -> UserAchievement | None:
        m = await self._s.get(UserAchievementModel, entity_id)
        return self._to_entity(m) if m else None

    async def get_by_user(self, user_id: UUID) -> list[UserAchievement]:
        stmt = select(UserAchievementModel).where(
            UserAchievementModel.user_id == user_id
        )
        result = await self._s.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()]

    async def has_achievement(self, user_id: UUID, achievement_id: UUID) -> bool:
        stmt = select(UserAchievementModel.id).where(
            UserAchievementModel.user_id == user_id,
            UserAchievementModel.achievement_id == achievement_id,
        )
        result = await self._s.execute(stmt)
        return result.scalar_one_or_none() is not None

    async def add(self, entity: UserAchievement) -> UserAchievement:
        self._s.add(self._to_model(entity))
        await self._s.flush()
        return entity

    async def update(self, entity: UserAchievement) -> UserAchievement:
        raise NotImplementedError("User achievements are immutable")

    async def delete(self, entity_id: UUID) -> None:
        m = await self._s.get(UserAchievementModel, entity_id)
        if m:
            await self._s.delete(m)
            await self._s.flush()

    async def list_all(self, limit: int = 100, offset: int = 0) -> list[UserAchievement]:
        stmt = select(UserAchievementModel).limit(limit).offset(offset)
        result = await self._s.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()]

    @staticmethod
    def _to_entity(m: UserAchievementModel) -> UserAchievement:
        return UserAchievement(
            id=m.id, user_id=m.user_id,
            achievement_id=m.achievement_id,
            unlocked_at=m.unlocked_at,
        )

    @staticmethod
    def _to_model(e: UserAchievement) -> UserAchievementModel:
        return UserAchievementModel(
            id=e.id, user_id=e.user_id,
            achievement_id=e.achievement_id,
            unlocked_at=e.unlocked_at,
        )


# ── Streak Log ───────────────────────────────────────────────────


class SqlAlchemyStreakLogRepository(StreakLogRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def get_by_id(self, entity_id: UUID) -> StreakLog | None:
        m = await self._s.get(StreakLogModel, entity_id)
        return self._to_entity(m) if m else None

    async def get_by_user_and_date(self, user_id: UUID, date: str) -> StreakLog | None:
        from datetime import datetime as dt
        target = dt.fromisoformat(date)
        stmt = select(StreakLogModel).where(
            StreakLogModel.user_id == user_id,
            func.date(StreakLogModel.date) == target.date(),
        )
        result = await self._s.execute(stmt)
        m = result.scalar_one_or_none()
        return self._to_entity(m) if m else None

    async def add(self, entity: StreakLog) -> StreakLog:
        self._s.add(self._to_model(entity))
        await self._s.flush()
        return entity

    async def update(self, entity: StreakLog) -> StreakLog:
        m = await self._s.get(StreakLogModel, entity.id)
        if m is None:
            raise ValueError(f"StreakLog {entity.id} not found")
        m.activity_count = entity.activity_count
        m.streak_frozen = entity.streak_frozen
        await self._s.flush()
        return entity

    async def delete(self, entity_id: UUID) -> None:
        m = await self._s.get(StreakLogModel, entity_id)
        if m:
            await self._s.delete(m)
            await self._s.flush()

    async def list_all(self, limit: int = 100, offset: int = 0) -> list[StreakLog]:
        stmt = select(StreakLogModel).limit(limit).offset(offset)
        result = await self._s.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()]

    @staticmethod
    def _to_entity(m: StreakLogModel) -> StreakLog:
        return StreakLog(
            id=m.id, user_id=m.user_id, date=m.date,
            activity_count=m.activity_count, streak_frozen=m.streak_frozen,
        )

    @staticmethod
    def _to_model(e: StreakLog) -> StreakLogModel:
        return StreakLogModel(
            id=e.id, user_id=e.user_id, date=e.date,
            activity_count=e.activity_count, streak_frozen=e.streak_frozen,
        )
