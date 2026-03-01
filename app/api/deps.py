"""FastAPI dependency-injection wiring.

All services are retrieved from the DI container, keeping route
handlers free of construction logic.
"""

from __future__ import annotations

from app.application.gamification.service import GamificationService
from app.application.learning.service import LearningService
from app.application.search.service import SearchService
from app.application.user.service import UserService


def get_user_service() -> UserService:
    from app.container import get_container
    return get_container().user_service()


def get_learning_service() -> LearningService:
    from app.container import get_container
    return get_container().learning_service()


def get_gamification_service() -> GamificationService:
    from app.container import get_container
    return get_container().gamification_service()


def get_search_service() -> SearchService:
    from app.container import get_container
    return get_container().search_service()
