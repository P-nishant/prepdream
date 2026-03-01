from __future__ import annotations

from abc import abstractmethod
from datetime import date
from uuid import UUID

from app.core.interfaces.repository import Repository
from app.domain.learning.entities import (
    Chunk,
    Module,
    Quiz,
    QuizAttempt,
    ReviewSchedule,
    Subject,
    UserProgress,
)


class SubjectRepository(Repository[Subject]):
    @abstractmethod
    async def get_active(self) -> list[Subject]: ...


class ModuleRepository(Repository[Module]):
    @abstractmethod
    async def get_by_subject(
        self, subject_id: UUID, include_inactive: bool = False
    ) -> list[Module]: ...

    @abstractmethod
    async def get_by_owner(self, owner_id: UUID) -> list[Module]: ...

    @abstractmethod
    async def get_next_in_order(self, subject_id: UUID, current_order: int) -> Module | None: ...


class ChunkRepository(Repository[Chunk]):
    @abstractmethod
    async def get_by_module(self, module_id: UUID) -> list[Chunk]: ...

    @abstractmethod
    async def count_by_module(self, module_id: UUID) -> int: ...

    @abstractmethod
    async def add_batch(self, entities: list[Chunk]) -> list[Chunk]: ...


class QuizRepository(Repository[Quiz]):
    @abstractmethod
    async def get_by_module(self, module_id: UUID) -> list[Quiz]: ...

    @abstractmethod
    async def get_by_chunk(self, chunk_id: UUID) -> list[Quiz]: ...


class QuizAttemptRepository(Repository[QuizAttempt]):
    @abstractmethod
    async def get_by_user_and_quiz(
        self, user_id: UUID, quiz_id: UUID
    ) -> list[QuizAttempt]: ...

    @abstractmethod
    async def get_by_user_and_module(
        self, user_id: UUID, module_id: UUID
    ) -> list[QuizAttempt]: ...

    @abstractmethod
    async def count_correct_by_user(self, user_id: UUID) -> int: ...


class UserProgressRepository(Repository[UserProgress]):
    @abstractmethod
    async def get_by_user_and_module(
        self, user_id: UUID, module_id: UUID
    ) -> UserProgress | None: ...

    @abstractmethod
    async def get_by_user_and_chunk(
        self, user_id: UUID, chunk_id: UUID
    ) -> UserProgress | None: ...

    @abstractmethod
    async def get_completed_chunks_count(
        self, user_id: UUID, module_id: UUID
    ) -> int: ...

    @abstractmethod
    async def get_all_by_user(self, user_id: UUID) -> list[UserProgress]: ...


class ReviewScheduleRepository(Repository[ReviewSchedule]):
    @abstractmethod
    async def get_due_reviews(
        self, user_id: UUID, as_of: date | None = None
    ) -> list[ReviewSchedule]: ...

    @abstractmethod
    async def get_by_user_and_chunk(
        self, user_id: UUID, chunk_id: UUID
    ) -> ReviewSchedule | None: ...

    @abstractmethod
    async def add_batch(self, entities: list[ReviewSchedule]) -> None: ...
