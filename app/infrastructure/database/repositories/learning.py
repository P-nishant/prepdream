from __future__ import annotations

from datetime import date
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.types import Difficulty, ProgressStatus, QuestionType
from app.domain.learning.entities import (
    Chunk, Module, Quiz, QuizAttempt, ReviewSchedule, Subject, UserProgress,
)
from app.domain.learning.repository import (
    ChunkRepository, ModuleRepository, QuizAttemptRepository, QuizRepository,
    ReviewScheduleRepository, SubjectRepository, UserProgressRepository,
)
from app.domain.learning.value_objects import UnlockCondition
from app.infrastructure.database.models.learning import (
    ChunkModel, ModuleModel, QuizAttemptModel, QuizModel,
    ReviewScheduleModel, SubjectModel, UserProgressModel,
)


# ── Subject ──────────────────────────────────────────────────────


class SqlAlchemySubjectRepository(SubjectRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def get_by_id(self, entity_id: UUID) -> Subject | None:
        m = await self._s.get(SubjectModel, entity_id)
        return self._to_entity(m) if m else None

    async def get_active(self) -> list[Subject]:
        stmt = select(SubjectModel).where(SubjectModel.is_active.is_(True)).order_by(SubjectModel.order_index)
        result = await self._s.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()]

    async def add(self, entity: Subject) -> Subject:
        self._s.add(self._to_model(entity))
        await self._s.flush()
        return entity

    async def update(self, entity: Subject) -> Subject:
        m = await self._s.get(SubjectModel, entity.id)
        if not m:
            raise ValueError(f"Subject {entity.id} not found")
        m.name, m.description, m.icon_url = entity.name, entity.description, entity.icon_url
        m.order_index, m.is_active = entity.order_index, entity.is_active
        await self._s.flush()
        return entity

    async def delete(self, entity_id: UUID) -> None:
        m = await self._s.get(SubjectModel, entity_id)
        if m:
            await self._s.delete(m)
            await self._s.flush()

    async def list_all(self, limit: int = 100, offset: int = 0) -> list[Subject]:
        stmt = select(SubjectModel).order_by(SubjectModel.order_index).limit(limit).offset(offset)
        result = await self._s.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()]

    @staticmethod
    def _to_entity(m: SubjectModel) -> Subject:
        return Subject(id=m.id, name=m.name, description=m.description,
                       icon_url=m.icon_url, order_index=m.order_index,
                       is_active=m.is_active, created_at=m.created_at)

    @staticmethod
    def _to_model(e: Subject) -> SubjectModel:
        return SubjectModel(id=e.id, name=e.name, description=e.description,
                            icon_url=e.icon_url, order_index=e.order_index, is_active=e.is_active)


# ── Module ───────────────────────────────────────────────────────


class SqlAlchemyModuleRepository(ModuleRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def get_by_id(self, entity_id: UUID) -> Module | None:
        m = await self._s.get(ModuleModel, entity_id)
        return self._to_entity(m) if m else None

    async def get_by_subject(self, subject_id: UUID, include_inactive: bool = False) -> list[Module]:
        stmt = select(ModuleModel).where(ModuleModel.subject_id == subject_id)
        if not include_inactive:
            stmt = stmt.where(ModuleModel.is_active.is_(True))
        stmt = stmt.order_by(ModuleModel.order_index)
        result = await self._s.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()]

    async def get_by_owner(self, owner_id: UUID) -> list[Module]:
        stmt = (select(ModuleModel)
                .where(ModuleModel.owner_id == owner_id)
                .order_by(ModuleModel.created_at.desc()))
        result = await self._s.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()]

    async def get_next_in_order(self, subject_id: UUID, current_order: int) -> Module | None:
        stmt = (select(ModuleModel)
                .where(ModuleModel.subject_id == subject_id, ModuleModel.order_index > current_order)
                .order_by(ModuleModel.order_index).limit(1))
        result = await self._s.execute(stmt)
        m = result.scalar_one_or_none()
        return self._to_entity(m) if m else None

    async def add(self, entity: Module) -> Module:
        self._s.add(self._to_model(entity))
        await self._s.flush()
        return entity

    async def update(self, entity: Module) -> Module:
        m = await self._s.get(ModuleModel, entity.id)
        if not m:
            raise ValueError(f"Module {entity.id} not found")
        m.name, m.description = entity.name, entity.description
        m.subject_id, m.owner_id = entity.subject_id, entity.owner_id
        m.order_index = entity.order_index
        m.unlock_condition = entity.unlock_condition.to_dict() if entity.unlock_condition else None
        m.estimated_minutes, m.difficulty = entity.estimated_minutes, entity.difficulty.value
        m.is_active = entity.is_active
        await self._s.flush()
        return entity

    async def delete(self, entity_id: UUID) -> None:
        m = await self._s.get(ModuleModel, entity_id)
        if m:
            await self._s.delete(m)
            await self._s.flush()

    async def list_all(self, limit: int = 100, offset: int = 0) -> list[Module]:
        stmt = select(ModuleModel).order_by(ModuleModel.order_index).limit(limit).offset(offset)
        result = await self._s.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()]

    @staticmethod
    def _to_entity(m: ModuleModel) -> Module:
        unlock = UnlockCondition.from_dict(m.unlock_condition) if m.unlock_condition else None
        return Module(id=m.id, subject_id=m.subject_id, owner_id=m.owner_id,
                      name=m.name, description=m.description, order_index=m.order_index,
                      unlock_condition=unlock, estimated_minutes=m.estimated_minutes,
                      difficulty=Difficulty(m.difficulty), is_active=m.is_active,
                      created_at=m.created_at)

    @staticmethod
    def _to_model(e: Module) -> ModuleModel:
        return ModuleModel(id=e.id, subject_id=e.subject_id, owner_id=e.owner_id,
                           name=e.name, description=e.description, order_index=e.order_index,
                           unlock_condition=e.unlock_condition.to_dict() if e.unlock_condition else None,
                           estimated_minutes=e.estimated_minutes,
                           difficulty=e.difficulty.value, is_active=e.is_active)


# ── Chunk ────────────────────────────────────────────────────────


class SqlAlchemyChunkRepository(ChunkRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def get_by_id(self, entity_id: UUID) -> Chunk | None:
        m = await self._s.get(ChunkModel, entity_id)
        return self._to_entity(m) if m else None

    async def get_by_module(self, module_id: UUID) -> list[Chunk]:
        stmt = (select(ChunkModel).where(ChunkModel.module_id == module_id)
                .order_by(ChunkModel.order_index))
        result = await self._s.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()]

    async def count_by_module(self, module_id: UUID) -> int:
        stmt = select(func.count()).select_from(ChunkModel).where(ChunkModel.module_id == module_id)
        result = await self._s.execute(stmt)
        return result.scalar_one()

    async def add(self, entity: Chunk) -> Chunk:
        self._s.add(self._to_model(entity))
        await self._s.flush()
        return entity

    async def add_batch(self, entities: list[Chunk]) -> list[Chunk]:
        for e in entities:
            self._s.add(self._to_model(e))
        await self._s.flush()
        return entities

    async def update(self, entity: Chunk) -> Chunk:
        m = await self._s.get(ChunkModel, entity.id)
        if not m:
            raise ValueError(f"Chunk {entity.id} not found")
        m.title, m.content, m.summary = entity.title, entity.content, entity.summary
        m.key_points, m.order_index = entity.key_points, entity.order_index
        m.reading_time_seconds, m.metadata_ = entity.reading_time_seconds, entity.metadata
        await self._s.flush()
        return entity

    async def delete(self, entity_id: UUID) -> None:
        m = await self._s.get(ChunkModel, entity_id)
        if m:
            await self._s.delete(m)
            await self._s.flush()

    async def list_all(self, limit: int = 100, offset: int = 0) -> list[Chunk]:
        stmt = select(ChunkModel).limit(limit).offset(offset)
        result = await self._s.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()]

    @staticmethod
    def _to_entity(m: ChunkModel) -> Chunk:
        return Chunk(id=m.id, module_id=m.module_id, title=m.title,
                     content=m.content, summary=m.summary,
                     key_points=m.key_points or [], order_index=m.order_index,
                     reading_time_seconds=m.reading_time_seconds,
                     metadata=m.metadata_ or {}, created_at=m.created_at)

    @staticmethod
    def _to_model(e: Chunk) -> ChunkModel:
        return ChunkModel(id=e.id, module_id=e.module_id, title=e.title,
                          content=e.content, summary=e.summary,
                          key_points=e.key_points, order_index=e.order_index,
                          reading_time_seconds=e.reading_time_seconds, metadata_=e.metadata)


# ── Quiz ─────────────────────────────────────────────────────────


class SqlAlchemyQuizRepository(QuizRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def get_by_id(self, entity_id: UUID) -> Quiz | None:
        m = await self._s.get(QuizModel, entity_id)
        return self._to_entity(m) if m else None

    async def get_by_module(self, module_id: UUID) -> list[Quiz]:
        stmt = select(QuizModel).where(QuizModel.module_id == module_id)
        result = await self._s.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()]

    async def get_by_chunk(self, chunk_id: UUID) -> list[Quiz]:
        stmt = select(QuizModel).where(QuizModel.chunk_id == chunk_id)
        result = await self._s.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()]

    async def add(self, entity: Quiz) -> Quiz:
        self._s.add(self._to_model(entity))
        await self._s.flush()
        return entity

    async def update(self, entity: Quiz) -> Quiz:
        m = await self._s.get(QuizModel, entity.id)
        if not m:
            raise ValueError(f"Quiz {entity.id} not found")
        m.question, m.question_type = entity.question, entity.question_type.value
        m.options, m.correct_answer = entity.options, entity.correct_answer
        m.explanation, m.difficulty = entity.explanation, entity.difficulty.value
        m.xp_reward = entity.xp_reward
        await self._s.flush()
        return entity

    async def delete(self, entity_id: UUID) -> None:
        m = await self._s.get(QuizModel, entity_id)
        if m:
            await self._s.delete(m)
            await self._s.flush()

    async def list_all(self, limit: int = 100, offset: int = 0) -> list[Quiz]:
        stmt = select(QuizModel).limit(limit).offset(offset)
        result = await self._s.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()]

    @staticmethod
    def _to_entity(m: QuizModel) -> Quiz:
        return Quiz(id=m.id, module_id=m.module_id, chunk_id=m.chunk_id,
                    question=m.question, question_type=QuestionType(m.question_type),
                    options=m.options, correct_answer=m.correct_answer,
                    explanation=m.explanation, difficulty=Difficulty(m.difficulty),
                    xp_reward=m.xp_reward, created_at=m.created_at)

    @staticmethod
    def _to_model(e: Quiz) -> QuizModel:
        return QuizModel(id=e.id, module_id=e.module_id, chunk_id=e.chunk_id,
                         question=e.question, question_type=e.question_type.value,
                         options=e.options, correct_answer=e.correct_answer,
                         explanation=e.explanation, difficulty=e.difficulty.value,
                         xp_reward=e.xp_reward)


# ── Quiz Attempt ─────────────────────────────────────────────────


class SqlAlchemyQuizAttemptRepository(QuizAttemptRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def get_by_id(self, entity_id: UUID) -> QuizAttempt | None:
        m = await self._s.get(QuizAttemptModel, entity_id)
        return self._to_entity(m) if m else None

    async def get_by_user_and_quiz(self, user_id: UUID, quiz_id: UUID) -> list[QuizAttempt]:
        stmt = select(QuizAttemptModel).where(
            QuizAttemptModel.user_id == user_id, QuizAttemptModel.quiz_id == quiz_id)
        result = await self._s.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()]

    async def get_by_user_and_module(self, user_id: UUID, module_id: UUID) -> list[QuizAttempt]:
        stmt = (select(QuizAttemptModel)
                .join(QuizModel, QuizAttemptModel.quiz_id == QuizModel.id)
                .where(QuizAttemptModel.user_id == user_id, QuizModel.module_id == module_id))
        result = await self._s.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()]

    async def count_correct_by_user(self, user_id: UUID) -> int:
        stmt = (select(func.count()).select_from(QuizAttemptModel)
                .where(QuizAttemptModel.user_id == user_id, QuizAttemptModel.is_correct.is_(True)))
        result = await self._s.execute(stmt)
        return result.scalar_one()

    async def add(self, entity: QuizAttempt) -> QuizAttempt:
        self._s.add(self._to_model(entity))
        await self._s.flush()
        return entity

    async def update(self, entity: QuizAttempt) -> QuizAttempt:
        raise NotImplementedError("Quiz attempts are immutable")

    async def delete(self, entity_id: UUID) -> None:
        m = await self._s.get(QuizAttemptModel, entity_id)
        if m:
            await self._s.delete(m)
            await self._s.flush()

    async def list_all(self, limit: int = 100, offset: int = 0) -> list[QuizAttempt]:
        stmt = select(QuizAttemptModel).limit(limit).offset(offset)
        result = await self._s.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()]

    @staticmethod
    def _to_entity(m: QuizAttemptModel) -> QuizAttempt:
        return QuizAttempt(id=m.id, user_id=m.user_id, quiz_id=m.quiz_id,
                           selected_answer=m.selected_answer, is_correct=m.is_correct,
                           time_taken_seconds=m.time_taken_seconds, attempted_at=m.attempted_at)

    @staticmethod
    def _to_model(e: QuizAttempt) -> QuizAttemptModel:
        return QuizAttemptModel(id=e.id, user_id=e.user_id, quiz_id=e.quiz_id,
                                selected_answer=e.selected_answer, is_correct=e.is_correct,
                                time_taken_seconds=e.time_taken_seconds, attempted_at=e.attempted_at)


# ── User Progress ────────────────────────────────────────────────


class SqlAlchemyUserProgressRepository(UserProgressRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def get_by_id(self, entity_id: UUID) -> UserProgress | None:
        m = await self._s.get(UserProgressModel, entity_id)
        return self._to_entity(m) if m else None

    async def get_by_user_and_module(self, user_id: UUID, module_id: UUID) -> UserProgress | None:
        stmt = select(UserProgressModel).where(
            UserProgressModel.user_id == user_id, UserProgressModel.module_id == module_id,
            UserProgressModel.chunk_id.is_(None))
        result = await self._s.execute(stmt)
        m = result.scalar_one_or_none()
        return self._to_entity(m) if m else None

    async def get_by_user_and_chunk(self, user_id: UUID, chunk_id: UUID) -> UserProgress | None:
        stmt = select(UserProgressModel).where(
            UserProgressModel.user_id == user_id, UserProgressModel.chunk_id == chunk_id)
        result = await self._s.execute(stmt)
        m = result.scalar_one_or_none()
        return self._to_entity(m) if m else None

    async def get_completed_chunks_count(self, user_id: UUID, module_id: UUID) -> int:
        stmt = (select(func.count()).select_from(UserProgressModel)
                .where(UserProgressModel.user_id == user_id,
                       UserProgressModel.module_id == module_id,
                       UserProgressModel.chunk_id.is_not(None),
                       UserProgressModel.status == ProgressStatus.COMPLETED.value))
        result = await self._s.execute(stmt)
        return result.scalar_one()

    async def get_all_by_user(self, user_id: UUID) -> list[UserProgress]:
        stmt = select(UserProgressModel).where(UserProgressModel.user_id == user_id)
        result = await self._s.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()]

    async def add(self, entity: UserProgress) -> UserProgress:
        self._s.add(self._to_model(entity))
        await self._s.flush()
        return entity

    async def update(self, entity: UserProgress) -> UserProgress:
        m = await self._s.get(UserProgressModel, entity.id)
        if not m:
            raise ValueError(f"UserProgress {entity.id} not found")
        m.status, m.completion_percent = entity.status.value, entity.completion_percent
        m.mastery_score = entity.mastery_score
        m.started_at, m.completed_at = entity.started_at, entity.completed_at
        await self._s.flush()
        return entity

    async def delete(self, entity_id: UUID) -> None:
        m = await self._s.get(UserProgressModel, entity_id)
        if m:
            await self._s.delete(m)
            await self._s.flush()

    async def list_all(self, limit: int = 100, offset: int = 0) -> list[UserProgress]:
        stmt = select(UserProgressModel).limit(limit).offset(offset)
        result = await self._s.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()]

    @staticmethod
    def _to_entity(m: UserProgressModel) -> UserProgress:
        return UserProgress(id=m.id, user_id=m.user_id, module_id=m.module_id,
                            chunk_id=m.chunk_id, status=ProgressStatus(m.status),
                            completion_percent=m.completion_percent, mastery_score=m.mastery_score,
                            started_at=m.started_at, completed_at=m.completed_at)

    @staticmethod
    def _to_model(e: UserProgress) -> UserProgressModel:
        return UserProgressModel(id=e.id, user_id=e.user_id, module_id=e.module_id,
                                 chunk_id=e.chunk_id, status=e.status.value,
                                 completion_percent=e.completion_percent, mastery_score=e.mastery_score,
                                 started_at=e.started_at, completed_at=e.completed_at)


# ── Review Schedule ──────────────────────────────────────────────


class SqlAlchemyReviewScheduleRepository(ReviewScheduleRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._s = session

    async def get_by_id(self, entity_id: UUID) -> ReviewSchedule | None:
        m = await self._s.get(ReviewScheduleModel, entity_id)
        return self._to_entity(m) if m else None

    async def get_due_reviews(self, user_id: UUID, as_of: date | None = None) -> list[ReviewSchedule]:
        as_of = as_of or date.today()
        stmt = (select(ReviewScheduleModel)
                .where(ReviewScheduleModel.user_id == user_id,
                       ReviewScheduleModel.next_review_date <= as_of)
                .order_by(ReviewScheduleModel.next_review_date))
        result = await self._s.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()]

    async def get_by_user_and_chunk(self, user_id: UUID, chunk_id: UUID) -> ReviewSchedule | None:
        stmt = select(ReviewScheduleModel).where(
            ReviewScheduleModel.user_id == user_id, ReviewScheduleModel.chunk_id == chunk_id)
        result = await self._s.execute(stmt)
        m = result.scalar_one_or_none()
        return self._to_entity(m) if m else None

    async def add(self, entity: ReviewSchedule) -> ReviewSchedule:
        self._s.add(self._to_model(entity))
        await self._s.flush()
        return entity

    async def add_batch(self, entities: list[ReviewSchedule]) -> None:
        for e in entities:
            self._s.add(self._to_model(e))
        await self._s.flush()

    async def update(self, entity: ReviewSchedule) -> ReviewSchedule:
        m = await self._s.get(ReviewScheduleModel, entity.id)
        if not m:
            raise ValueError(f"ReviewSchedule {entity.id} not found")
        m.ease_factor, m.interval_days = entity.ease_factor, entity.interval_days
        m.repetition_count = entity.repetition_count
        m.next_review_date, m.last_reviewed_at = entity.next_review_date, entity.last_reviewed_at
        await self._s.flush()
        return entity

    async def delete(self, entity_id: UUID) -> None:
        m = await self._s.get(ReviewScheduleModel, entity_id)
        if m:
            await self._s.delete(m)
            await self._s.flush()

    async def list_all(self, limit: int = 100, offset: int = 0) -> list[ReviewSchedule]:
        stmt = select(ReviewScheduleModel).limit(limit).offset(offset)
        result = await self._s.execute(stmt)
        return [self._to_entity(m) for m in result.scalars().all()]

    @staticmethod
    def _to_entity(m: ReviewScheduleModel) -> ReviewSchedule:
        return ReviewSchedule(id=m.id, user_id=m.user_id, chunk_id=m.chunk_id,
                              ease_factor=m.ease_factor, interval_days=m.interval_days,
                              repetition_count=m.repetition_count,
                              next_review_date=m.next_review_date, last_reviewed_at=m.last_reviewed_at)

    @staticmethod
    def _to_model(e: ReviewSchedule) -> ReviewScheduleModel:
        return ReviewScheduleModel(id=e.id, user_id=e.user_id, chunk_id=e.chunk_id,
                                   ease_factor=e.ease_factor, interval_days=e.interval_days,
                                   repetition_count=e.repetition_count,
                                   next_review_date=e.next_review_date, last_reviewed_at=e.last_reviewed_at)
