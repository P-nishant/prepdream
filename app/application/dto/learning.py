from __future__ import annotations

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.core.types import Difficulty, ProgressStatus, QuestionType


# ── Pagination ───────────────────────────────────────────────────


class PaginationParams(BaseModel):
    limit: int = Field(default=50, ge=1, le=200)
    offset: int = Field(default=0, ge=0)


# ── Subject ──────────────────────────────────────────────────────


class SubjectResponse(BaseModel):
    id: UUID
    name: str
    description: str
    icon_url: str | None
    order_index: int
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class CreateSubjectRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: str = ""
    icon_url: str | None = None
    order_index: int = 0


# ── Module ───────────────────────────────────────────────────────


class ModuleResponse(BaseModel):
    id: UUID
    subject_id: UUID | None
    owner_id: UUID | None
    name: str
    description: str
    order_index: int
    unlock_condition: dict | None
    estimated_minutes: int
    difficulty: str
    is_active: bool
    is_unlocked: bool = False
    is_personal: bool = False
    created_at: datetime

    model_config = {"from_attributes": True}


class CreateModuleRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: str = ""
    order_index: int = 0
    depends_on_module_id: UUID | None = None
    required_completion_percent: float = 80.0
    estimated_minutes: int = 30
    difficulty: Difficulty = Difficulty.MEDIUM


# ── Chunk ────────────────────────────────────────────────────────


class ChunkResponse(BaseModel):
    id: UUID
    module_id: UUID
    title: str
    content: str
    summary: str
    key_points: list[str]
    order_index: int
    reading_time_seconds: int
    is_completed: bool = False

    model_config = {"from_attributes": True}


class CreateChunkRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    content: str = Field(..., min_length=1)
    summary: str = ""
    key_points: list[str] = Field(default_factory=list)
    order_index: int = 0
    reading_time_seconds: int = 180
    metadata: dict = Field(default_factory=dict)


# ── Quiz ─────────────────────────────────────────────────────────


class QuizResponse(BaseModel):
    id: UUID
    module_id: UUID
    chunk_id: UUID | None
    question: str
    question_type: str
    options: list[str] | None
    difficulty: str
    xp_reward: int

    model_config = {"from_attributes": True}


class QuizWithAnswerResponse(QuizResponse):
    correct_answer: str
    explanation: str


class CreateQuizRequest(BaseModel):
    chunk_id: UUID | None = None
    question: str = Field(..., min_length=1)
    question_type: QuestionType = QuestionType.MCQ
    options: list[str] | None = None
    correct_answer: str = Field(..., min_length=1)
    explanation: str = ""
    difficulty: Difficulty = Difficulty.MEDIUM
    xp_reward: int = 10


class SubmitQuizAnswerRequest(BaseModel):
    selected_answer: str
    time_taken_seconds: int = Field(..., ge=0)


class QuizAttemptResponse(BaseModel):
    id: UUID
    quiz_id: UUID
    selected_answer: str
    is_correct: bool
    correct_answer: str
    explanation: str
    xp_earned: int
    time_taken_seconds: int

    model_config = {"from_attributes": True}


# ── Progress ─────────────────────────────────────────────────────


class ProgressResponse(BaseModel):
    module_id: UUID
    status: str
    completion_percent: float
    mastery_score: float
    chunks_completed: int
    chunks_total: int
    started_at: datetime | None
    completed_at: datetime | None

    model_config = {"from_attributes": True}


# ── Review ───────────────────────────────────────────────────────


class ReviewResponse(BaseModel):
    id: UUID
    chunk_id: UUID
    chunk_title: str = ""
    ease_factor: float
    interval_days: int
    repetition_count: int
    next_review_date: date | None

    model_config = {"from_attributes": True}


class SubmitReviewRequest(BaseModel):
    quality: int = Field(..., ge=0, le=5)


# ── Learning Path (Personal Modules) ────────────────────────────


class UploadBookRequest(BaseModel):
    name: str = Field(default="", max_length=255)
    description: str = ""
    difficulty: Difficulty = Difficulty.MEDIUM


class LearningPathResponse(BaseModel):
    id: UUID
    name: str
    description: str
    difficulty: str
    estimated_minutes: int
    chunks_count: int
    completion_percent: float
    created_at: datetime

    model_config = {"from_attributes": True}


class LearningPathDetailResponse(LearningPathResponse):
    chunks: list[ChunkResponse]
