from enum import Enum
from uuid import UUID
from typing import NewType

UserId = NewType("UserId", UUID)
SubjectId = NewType("SubjectId", UUID)
ModuleId = NewType("ModuleId", UUID)
ChunkId = NewType("ChunkId", UUID)
QuizId = NewType("QuizId", UUID)
EventId = NewType("EventId", UUID)
AchievementId = NewType("AchievementId", UUID)


class Difficulty(str, Enum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class QuestionType(str, Enum):
    MCQ = "mcq"
    TRUE_FALSE = "true_false"
    SHORT_ANSWER = "short_answer"
    FILL_BLANK = "fill_blank"


class ProgressStatus(str, Enum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class XPSource(str, Enum):
    QUIZ = "quiz"
    STREAK = "streak"
    EVENT = "event"
    CHALLENGE = "challenge"
    BONUS = "bonus"
    MODULE_COMPLETION = "module_completion"
    CHUNK_COMPLETION = "chunk_completion"
    FEYNMAN = "feynman"


class RSVPStatus(str, Enum):
    REGISTERED = "registered"
    ATTENDED = "attended"
    CANCELLED = "cancelled"


class EventType(str, Enum):
    MOCK_TEST = "mock_test"
    LIVE_DOUBT = "live_doubt"
    WEBINAR = "webinar"
    CHALLENGE = "challenge"
