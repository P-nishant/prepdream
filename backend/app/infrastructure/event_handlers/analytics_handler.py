"""Event handlers that capture analytics data from domain events.

In Phase 1 these just log structured data.  In Phase 2 they can push
to Elasticsearch, a data warehouse, or an analytics platform.
"""

from __future__ import annotations

import json
import logging

from app.domain.learning.events import (
    ChunkCompleted,
    ModuleCompleted,
    QuizAttempted,
    ReviewCompleted,
)
from app.domain.search.events import SearchPerformed
from app.domain.user.events import StreakBroken, StreakUpdated, UserRegistered

logger = logging.getLogger(__name__)


class AnalyticsEventHandler:
    """Captures domain events as structured analytics entries."""

    async def on_user_registered(self, event: UserRegistered) -> None:
        self._log_event("user_registered", {
            "user_id": str(event.user_id),
            "email": event.email,
        })

    async def on_chunk_completed(self, event: ChunkCompleted) -> None:
        self._log_event("chunk_completed", {
            "user_id": str(event.user_id),
            "chunk_id": str(event.chunk_id),
            "module_id": str(event.module_id),
        })

    async def on_quiz_attempted(self, event: QuizAttempted) -> None:
        self._log_event("quiz_attempted", {
            "user_id": str(event.user_id),
            "quiz_id": str(event.quiz_id),
            "is_correct": event.is_correct,
            "time_taken_seconds": event.time_taken_seconds,
        })

    async def on_module_completed(self, event: ModuleCompleted) -> None:
        self._log_event("module_completed", {
            "user_id": str(event.user_id),
            "module_id": str(event.module_id),
            "subject_id": str(event.subject_id),
            "completion_percent": event.completion_percent,
        })

    async def on_streak_updated(self, event: StreakUpdated) -> None:
        self._log_event("streak_updated", {
            "user_id": str(event.user_id),
            "new_streak": event.new_streak,
        })

    async def on_streak_broken(self, event: StreakBroken) -> None:
        self._log_event("streak_broken", {
            "user_id": str(event.user_id),
            "previous_streak": event.previous_streak,
        })

    async def on_search_performed(self, event: SearchPerformed) -> None:
        self._log_event("search_performed", {
            "user_id": str(event.user_id),
            "query": event.query,
            "results_count": event.results_count,
        })

    async def on_review_completed(self, event: ReviewCompleted) -> None:
        self._log_event("review_completed", {
            "user_id": str(event.user_id),
            "chunk_id": str(event.chunk_id),
            "quality": event.quality,
        })

    @staticmethod
    def _log_event(event_name: str, data: dict) -> None:
        logger.info("ANALYTICS | %s | %s", event_name, json.dumps(data))
