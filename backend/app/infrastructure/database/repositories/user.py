from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.user.entities import User
from app.domain.user.repository import UserRepository
from app.domain.user.value_objects import DisplayName, Email
from app.infrastructure.database.models.user import UserModel


class SqlAlchemyUserRepository(UserRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, entity_id: UUID) -> User | None:
        model = await self._session.get(UserModel, entity_id)
        return self._to_entity(model) if model else None

    async def get_by_email(self, email: str) -> User | None:
        stmt = select(UserModel).where(UserModel.email == email)
        result = await self._session.execute(stmt)
        model = result.scalar_one_or_none()
        return self._to_entity(model) if model else None

    async def email_exists(self, email: str) -> bool:
        stmt = select(UserModel.id).where(UserModel.email == email)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none() is not None

    async def add(self, entity: User) -> User:
        model = self._to_model(entity)
        self._session.add(model)
        await self._session.flush()
        return entity

    async def update(self, entity: User) -> User:
        model = await self._session.get(UserModel, entity.id)
        if model is None:
            raise ValueError(f"User {entity.id} not found")
        model.email = str(entity.email)
        model.password_hash = entity.password_hash
        model.display_name = str(entity.display_name)
        model.avatar_url = entity.avatar_url
        model.total_xp = entity.total_xp
        model.level = entity.level
        model.current_streak = entity.current_streak
        model.longest_streak = entity.longest_streak
        model.streak_freeze_available = entity.streak_freeze_available
        model.last_active_date = entity.last_active_date
        await self._session.flush()
        return entity

    async def delete(self, entity_id: UUID) -> None:
        model = await self._session.get(UserModel, entity_id)
        if model:
            await self._session.delete(model)
            await self._session.flush()

    async def list_all(self, limit: int = 100, offset: int = 0) -> list[User]:
        stmt = select(UserModel).limit(limit).offset(offset)
        result = await self._session.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()]

    # ── Mappers ──────────────────────────────────────────────

    @staticmethod
    def _to_entity(model: UserModel) -> User:
        user = User(
            id=model.id,
            email=Email(model.email),
            password_hash=model.password_hash,
            display_name=DisplayName(model.display_name),
            avatar_url=model.avatar_url,
            total_xp=model.total_xp,
            level=model.level,
            current_streak=model.current_streak,
            longest_streak=model.longest_streak,
            streak_freeze_available=model.streak_freeze_available,
            last_active_date=model.last_active_date,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )
        return user

    @staticmethod
    def _to_model(entity: User) -> UserModel:
        return UserModel(
            id=entity.id,
            email=str(entity.email),
            password_hash=entity.password_hash,
            display_name=str(entity.display_name),
            avatar_url=entity.avatar_url,
            total_xp=entity.total_xp,
            level=entity.level,
            current_streak=entity.current_streak,
            longest_streak=entity.longest_streak,
            streak_freeze_available=entity.streak_freeze_available,
            last_active_date=entity.last_active_date,
        )
