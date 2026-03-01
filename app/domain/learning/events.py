from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from app.core.events.base import DomainEvent


@dataclass(frozen=True)
class ChunkCompleted(DomainEvent):
    user_id: UUID = None  # type: ignore[assignment]
    chunk_id: UUID = None  # type: ignore[assignment]
    module_id: UUID = None  # type: ignore[assignment]


@dataclass(frozen=True)
class QuizAttempted(DomainEvent):
    user_id: UUID = None  # type: ignore[assignment]
    quiz_id: UUID = None  # type: ignore[assignment]
    module_id: UUID = None  # type: ignore[assignment]
    is_correct: bool = False
    time_taken_seconds: int = 0


@dataclass(frozen=True)
class ModuleCompleted(DomainEvent):
    user_id: UUID = None  # type: ignore[assignment]
    module_id: UUID = None  # type: ignore[assignment]
    subject_id: UUID | None = None
    completion_percent: float = 0.0


@dataclass(frozen=True)
class ModuleUnlocked(DomainEvent):
    user_id: UUID = None  # type: ignore[assignment]
    module_id: UUID = None  # type: ignore[assignment]


@dataclass(frozen=True)
class ReviewDue(DomainEvent):
    user_id: UUID = None  # type: ignore[assignment]
    chunk_id: UUID = None  # type: ignore[assignment]
    review_count: int = 0


@dataclass(frozen=True)
class ReviewCompleted(DomainEvent):
    user_id: UUID = None  # type: ignore[assignment]
    chunk_id: UUID = None  # type: ignore[assignment]
    quality: int = 0


@dataclass(frozen=True)
class BookProcessed(DomainEvent):
    user_id: UUID = None  # type: ignore[assignment]
    module_id: UUID = None  # type: ignore[assignment]
    filename: str = ""
    chunks_created: int = 0
