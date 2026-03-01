from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from uuid import UUID, uuid4

from app.core.events.base import AggregateRoot
from app.core.types import Difficulty, ProgressStatus, QuestionType
from app.domain.learning.events import (
    ChunkCompleted,
    ModuleCompleted,
    ModuleUnlocked,
    QuizAttempted,
    ReviewCompleted,
)
from app.domain.learning.value_objects import MasteryScore, UnlockCondition


class Subject:
    def __init__(
        self,
        id: UUID,
        name: str,
        description: str,
        icon_url: str | None = None,
        order_index: int = 0,
        is_active: bool = True,
        created_at: datetime | None = None,
    ) -> None:
        self.id = id
        self.name = name
        self.description = description
        self.icon_url = icon_url
        self.order_index = order_index
        self.is_active = is_active
        self.created_at = created_at or datetime.now(timezone.utc)

    @classmethod
    def create(cls, name: str, description: str, order_index: int = 0) -> Subject:
        return cls(id=uuid4(), name=name, description=description, order_index=order_index)


class Module(AggregateRoot):
    def __init__(
        self,
        id: UUID,
        name: str,
        description: str,
        subject_id: UUID | None = None,
        owner_id: UUID | None = None,
        order_index: int = 0,
        unlock_condition: UnlockCondition | None = None,
        estimated_minutes: int = 30,
        difficulty: Difficulty = Difficulty.MEDIUM,
        is_active: bool = True,
        created_at: datetime | None = None,
    ) -> None:
        super().__init__()
        self.id = id
        self.subject_id = subject_id
        self.owner_id = owner_id
        self.name = name
        self.description = description
        self.order_index = order_index
        self.unlock_condition = unlock_condition
        self.estimated_minutes = estimated_minutes
        self.difficulty = difficulty
        self.is_active = is_active
        self.created_at = created_at or datetime.now(timezone.utc)

    @property
    def is_personal(self) -> bool:
        return self.owner_id is not None

    @classmethod
    def create(
        cls,
        name: str,
        description: str,
        subject_id: UUID | None = None,
        owner_id: UUID | None = None,
        order_index: int = 0,
        unlock_condition: UnlockCondition | None = None,
        difficulty: Difficulty = Difficulty.MEDIUM,
        estimated_minutes: int = 30,
    ) -> Module:
        return cls(
            id=uuid4(),
            subject_id=subject_id,
            owner_id=owner_id,
            name=name,
            description=description,
            order_index=order_index,
            unlock_condition=unlock_condition,
            difficulty=difficulty,
            estimated_minutes=estimated_minutes,
        )

    def can_unlock(self, prerequisite_completion: float) -> bool:
        if self.unlock_condition is None:
            return True
        return self.unlock_condition.is_satisfied(prerequisite_completion)

    def try_unlock(self, user_id: UUID, prerequisite_completion: float) -> bool:
        if self.can_unlock(prerequisite_completion):
            self._record_event(ModuleUnlocked(user_id=user_id, module_id=self.id))
            return True
        return False


class Chunk:
    def __init__(
        self,
        id: UUID,
        module_id: UUID,
        title: str,
        content: str,
        summary: str = "",
        key_points: list[str] | None = None,
        order_index: int = 0,
        reading_time_seconds: int = 180,
        metadata: dict | None = None,
        created_at: datetime | None = None,
    ) -> None:
        self.id = id
        self.module_id = module_id
        self.title = title
        self.content = content
        self.summary = summary
        self.key_points = key_points or []
        self.order_index = order_index
        self.reading_time_seconds = reading_time_seconds
        self.metadata = metadata or {}
        self.created_at = created_at or datetime.now(timezone.utc)

    @classmethod
    def create(
        cls,
        module_id: UUID,
        title: str,
        content: str,
        summary: str,
        key_points: list[str],
        order_index: int,
        reading_time_seconds: int = 180,
        metadata: dict | None = None,
    ) -> Chunk:
        return cls(
            id=uuid4(),
            module_id=module_id,
            title=title,
            content=content,
            summary=summary,
            key_points=key_points,
            order_index=order_index,
            reading_time_seconds=reading_time_seconds,
            metadata=metadata,
        )


class Quiz:
    def __init__(
        self,
        id: UUID,
        module_id: UUID,
        question: str,
        question_type: QuestionType,
        correct_answer: str,
        explanation: str,
        difficulty: Difficulty,
        xp_reward: int = 10,
        chunk_id: UUID | None = None,
        options: list[str] | None = None,
        created_at: datetime | None = None,
    ) -> None:
        self.id = id
        self.module_id = module_id
        self.chunk_id = chunk_id
        self.question = question
        self.question_type = question_type
        self.options = options
        self.correct_answer = correct_answer
        self.explanation = explanation
        self.difficulty = difficulty
        self.xp_reward = xp_reward
        self.created_at = created_at or datetime.now(timezone.utc)

    def check_answer(self, answer: str) -> bool:
        return answer.strip().lower() == self.correct_answer.strip().lower()


class UserProgress(AggregateRoot):
    """Tracks a user's advancement through a specific module/chunk."""

    def __init__(
        self,
        id: UUID,
        user_id: UUID,
        module_id: UUID,
        chunk_id: UUID | None = None,
        status: ProgressStatus = ProgressStatus.NOT_STARTED,
        completion_percent: float = 0.0,
        mastery_score: float = 0.0,
        started_at: datetime | None = None,
        completed_at: datetime | None = None,
    ) -> None:
        super().__init__()
        self.id = id
        self.user_id = user_id
        self.module_id = module_id
        self.chunk_id = chunk_id
        self.status = status
        self.completion_percent = completion_percent
        self.mastery_score = mastery_score
        self.started_at = started_at
        self.completed_at = completed_at

    @property
    def is_completed(self) -> bool:
        return self.status == ProgressStatus.COMPLETED

    @classmethod
    def start(cls, user_id: UUID, module_id: UUID, chunk_id: UUID | None = None) -> UserProgress:
        return cls(
            id=uuid4(),
            user_id=user_id,
            module_id=module_id,
            chunk_id=chunk_id,
            status=ProgressStatus.IN_PROGRESS,
            started_at=datetime.now(timezone.utc),
        )

    def mark_chunk_completed(self, total_chunks: int, completed_chunks: int) -> None:
        self.status = ProgressStatus.COMPLETED
        self.completion_percent = (completed_chunks / total_chunks) * 100 if total_chunks > 0 else 0
        self.completed_at = datetime.now(timezone.utc)
        if self.chunk_id:
            self._record_event(
                ChunkCompleted(
                    user_id=self.user_id,
                    chunk_id=self.chunk_id,
                    module_id=self.module_id,
                )
            )

    def update_mastery(self, mastery: MasteryScore) -> None:
        self.mastery_score = mastery.value

    def complete_module(self, subject_id: UUID | None) -> None:
        self.status = ProgressStatus.COMPLETED
        self.completion_percent = 100.0
        self.completed_at = datetime.now(timezone.utc)
        self._record_event(
            ModuleCompleted(
                user_id=self.user_id,
                module_id=self.module_id,
                subject_id=subject_id,
                completion_percent=self.completion_percent,
            )
        )


class QuizAttempt:
    """Value-like entity recording a single quiz attempt."""

    def __init__(
        self,
        id: UUID,
        user_id: UUID,
        quiz_id: UUID,
        selected_answer: str,
        is_correct: bool,
        time_taken_seconds: int,
        attempted_at: datetime | None = None,
    ) -> None:
        self.id = id
        self.user_id = user_id
        self.quiz_id = quiz_id
        self.selected_answer = selected_answer
        self.is_correct = is_correct
        self.time_taken_seconds = time_taken_seconds
        self.attempted_at = attempted_at or datetime.now(timezone.utc)

    @classmethod
    def create(
        cls,
        user_id: UUID,
        quiz: Quiz,
        selected_answer: str,
        time_taken_seconds: int,
    ) -> QuizAttempt:
        return cls(
            id=uuid4(),
            user_id=user_id,
            quiz_id=quiz.id,
            selected_answer=selected_answer,
            is_correct=quiz.check_answer(selected_answer),
            time_taken_seconds=time_taken_seconds,
        )


class ReviewSchedule(AggregateRoot):
    """SM-2 spaced-repetition schedule for a single chunk."""

    DEFAULT_EASE_FACTOR = 2.5
    MIN_EASE_FACTOR = 1.3

    def __init__(
        self,
        id: UUID,
        user_id: UUID,
        chunk_id: UUID,
        ease_factor: float = DEFAULT_EASE_FACTOR,
        interval_days: int = 0,
        repetition_count: int = 0,
        next_review_date: date | None = None,
        last_reviewed_at: datetime | None = None,
    ) -> None:
        super().__init__()
        self.id = id
        self.user_id = user_id
        self.chunk_id = chunk_id
        self.ease_factor = ease_factor
        self.interval_days = interval_days
        self.repetition_count = repetition_count
        self.next_review_date = next_review_date
        self.last_reviewed_at = last_reviewed_at

    @classmethod
    def create(cls, user_id: UUID, chunk_id: UUID) -> ReviewSchedule:
        return cls(
            id=uuid4(),
            user_id=user_id,
            chunk_id=chunk_id,
            next_review_date=date.today() + timedelta(days=1),
        )

    def record_review(self, quality: int) -> None:
        """Update schedule using SM-2 algorithm.  quality: 0-5."""
        quality = max(0, min(5, quality))

        if quality >= 3:
            if self.repetition_count == 0:
                self.interval_days = 1
            elif self.repetition_count == 1:
                self.interval_days = 3
            else:
                self.interval_days = round(self.interval_days * self.ease_factor)

            self.ease_factor = max(
                self.MIN_EASE_FACTOR,
                self.ease_factor + 0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02),
            )
            self.repetition_count += 1
        else:
            self.repetition_count = 0
            self.interval_days = 1

        self.next_review_date = date.today() + timedelta(days=self.interval_days)
        self.last_reviewed_at = datetime.now(timezone.utc)

        self._record_event(
            ReviewCompleted(
                user_id=self.user_id,
                chunk_id=self.chunk_id,
                quality=quality,
            )
        )
