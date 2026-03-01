"""Abstract Unit of Work with typed repository properties.

Application services depend on this interface (not the concrete
SqlAlchemy implementation), satisfying the Dependency Inversion Principle.
"""

from __future__ import annotations

from abc import abstractmethod
from types import TracebackType
from typing import Type

from app.core.interfaces.unit_of_work import UnitOfWork
from app.domain.gamification.repository import (
    AchievementRepository,
    StreakLogRepository,
    UserAchievementRepository,
    XPLogRepository,
)
from app.domain.learning.repository import (
    ChunkRepository,
    ModuleRepository,
    QuizAttemptRepository,
    QuizRepository,
    ReviewScheduleRepository,
    SubjectRepository,
    UserProgressRepository,
)
from app.domain.user.repository import UserRepository


class AbstractUnitOfWork(UnitOfWork):
    """Unit of Work that exposes all domain repositories.

    Concrete implementations must initialise these in ``__aenter__``
    so that every repository within a single use-case shares one
    database session / transaction.
    """

    users: UserRepository
    subjects: SubjectRepository
    modules: ModuleRepository
    chunks: ChunkRepository
    quizzes: QuizRepository
    quiz_attempts: QuizAttemptRepository
    progress: UserProgressRepository
    reviews: ReviewScheduleRepository
    xp_logs: XPLogRepository
    achievements: AchievementRepository
    user_achievements: UserAchievementRepository
    streak_logs: StreakLogRepository

    @abstractmethod
    async def __aenter__(self) -> AbstractUnitOfWork: ...

    @abstractmethod
    async def __aexit__(
        self,
        exc_type: Type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None: ...

    @abstractmethod
    async def commit(self) -> None: ...

    @abstractmethod
    async def rollback(self) -> None: ...
