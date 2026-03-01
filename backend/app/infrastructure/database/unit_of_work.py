from __future__ import annotations

from types import TracebackType
from typing import Type

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.application.interfaces.unit_of_work import AbstractUnitOfWork
from app.infrastructure.database.repositories.gamification import (
    SqlAlchemyAchievementRepository,
    SqlAlchemyStreakLogRepository,
    SqlAlchemyUserAchievementRepository,
    SqlAlchemyXPLogRepository,
)
from app.infrastructure.database.repositories.learning import (
    SqlAlchemyChunkRepository,
    SqlAlchemyModuleRepository,
    SqlAlchemyQuizAttemptRepository,
    SqlAlchemyQuizRepository,
    SqlAlchemyReviewScheduleRepository,
    SqlAlchemySubjectRepository,
    SqlAlchemyUserProgressRepository,
)
from app.infrastructure.database.repositories.user import SqlAlchemyUserRepository


class SqlAlchemyUnitOfWork(AbstractUnitOfWork):
    """Concrete unit-of-work backed by a single SQLAlchemy async session.

    All repositories created inside ``__aenter__`` share the same session
    so that writes within a single use-case are atomic.
    """

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def __aenter__(self) -> SqlAlchemyUnitOfWork:
        self._session: AsyncSession = self._session_factory()

        self.users = SqlAlchemyUserRepository(self._session)
        self.subjects = SqlAlchemySubjectRepository(self._session)
        self.modules = SqlAlchemyModuleRepository(self._session)
        self.chunks = SqlAlchemyChunkRepository(self._session)
        self.quizzes = SqlAlchemyQuizRepository(self._session)
        self.quiz_attempts = SqlAlchemyQuizAttemptRepository(self._session)
        self.progress = SqlAlchemyUserProgressRepository(self._session)
        self.reviews = SqlAlchemyReviewScheduleRepository(self._session)
        self.xp_logs = SqlAlchemyXPLogRepository(self._session)
        self.achievements = SqlAlchemyAchievementRepository(self._session)
        self.user_achievements = SqlAlchemyUserAchievementRepository(self._session)
        self.streak_logs = SqlAlchemyStreakLogRepository(self._session)

        return self

    async def __aexit__(
        self,
        exc_type: Type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if exc_type is not None:
            await self.rollback()
        await self._session.close()

    async def commit(self) -> None:
        await self._session.commit()

    async def rollback(self) -> None:
        await self._session.rollback()
