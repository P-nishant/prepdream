"""Dependency Injection Container.

Wires together all infrastructure implementations and application
services.  The container is created once at startup and accessed
via ``get_container()`` throughout the application.

To swap an implementation (e.g. local embedding -> OpenAI embedding),
change the wiring here — zero changes in domain, application, or API code.
"""

from __future__ import annotations

import logging

from app.config import Settings
from app.core.events.bus import EventBus
from app.core.security import PasswordHasher, TokenService

from app.infrastructure.ai.local_embedding import LocalEmbeddingService
from app.infrastructure.ai.local_llm import OllamaLLMService
from app.infrastructure.ai.pdf_processor import LocalPdfProcessor
from app.infrastructure.cache.memory_cache import InMemoryCacheService
from app.infrastructure.database.session import create_engine, create_session_factory
from app.infrastructure.database.unit_of_work import SqlAlchemyUnitOfWork
from app.infrastructure.event_handlers.analytics_handler import AnalyticsEventHandler
from app.infrastructure.event_handlers.gamification_handler import GamificationEventHandler
from app.infrastructure.vector_store.chroma_store import ChromaVectorStore

from app.domain.gamification.events import LeveledUp
from app.domain.learning.events import (
    BookProcessed,
    ChunkCompleted,
    ModuleCompleted,
    QuizAttempted,
    ReviewCompleted,
)
from app.domain.search.events import SearchPerformed
from app.domain.user.events import StreakBroken, StreakUpdated, UserRegistered

from app.application.gamification.service import GamificationService
from app.application.learning.service import LearningService
from app.application.search.service import SearchService
from app.application.user.service import UserService

logger = logging.getLogger(__name__)

_container: Container | None = None


class Container:
    """Composition root — constructs and holds all shared instances."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

        # ── Core infrastructure ──────────────────────────────
        self.engine = create_engine(settings.DATABASE_URL, echo=settings.DATABASE_ECHO)
        self.session_factory = create_session_factory(self.engine)

        self.password_hasher = PasswordHasher()
        self.token_service = TokenService(
            secret_key=settings.JWT_SECRET_KEY,
            algorithm=settings.JWT_ALGORITHM,
            access_token_expire_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
            refresh_token_expire_days=settings.REFRESH_TOKEN_EXPIRE_DAYS,
        )

        # ── Cache (swap InMemoryCacheService -> RedisCacheService here) ──
        self.cache = InMemoryCacheService()

        # ── AI layer (swap local -> cloud implementations here) ──
        self.embedding = LocalEmbeddingService(
            model_name=settings.EMBEDDING_MODEL_NAME,
            dimension=settings.EMBEDDING_DIMENSION,
        )
        self.llm = OllamaLLMService(
            base_url=settings.LLM_BASE_URL,
            model_name=settings.LLM_MODEL_NAME,
        )
        self.vector_store = ChromaVectorStore(
            persist_dir=settings.CHROMA_PERSIST_DIR,
            collection_name=settings.CHROMA_COLLECTION_NAME,
        )

        # ── PDF processor (swap local -> cloud document intelligence) ──
        self.pdf_processor = LocalPdfProcessor()

        # ── Event bus + handlers ─────────────────────────────
        self.event_bus = EventBus()
        self._register_event_handlers()

        logger.info("Container initialised")

    def _register_event_handlers(self) -> None:
        gamification = GamificationEventHandler(cache=self.cache)
        analytics = AnalyticsEventHandler()

        self.event_bus.subscribe(ChunkCompleted, gamification.on_chunk_completed)
        self.event_bus.subscribe(QuizAttempted, gamification.on_quiz_attempted)
        self.event_bus.subscribe(ModuleCompleted, gamification.on_module_completed)
        self.event_bus.subscribe(StreakUpdated, gamification.on_streak_updated)
        self.event_bus.subscribe(ReviewCompleted, gamification.on_review_completed)

        self.event_bus.subscribe(UserRegistered, analytics.on_user_registered)
        self.event_bus.subscribe(ChunkCompleted, analytics.on_chunk_completed)
        self.event_bus.subscribe(QuizAttempted, analytics.on_quiz_attempted)
        self.event_bus.subscribe(ModuleCompleted, analytics.on_module_completed)
        self.event_bus.subscribe(StreakUpdated, analytics.on_streak_updated)
        self.event_bus.subscribe(StreakBroken, analytics.on_streak_broken)
        self.event_bus.subscribe(SearchPerformed, analytics.on_search_performed)
        self.event_bus.subscribe(ReviewCompleted, analytics.on_review_completed)

    # ── Service factories ────────────────────────────────────
    # Each call creates a fresh UoW so services get their own
    # transactional boundary per request.

    def user_service(self) -> UserService:
        return UserService(
            uow=SqlAlchemyUnitOfWork(self.session_factory),
            event_bus=self.event_bus,
            password_hasher=self.password_hasher,
            token_service=self.token_service,
            cache=self.cache,
        )

    def learning_service(self) -> LearningService:
        return LearningService(
            uow=SqlAlchemyUnitOfWork(self.session_factory),
            event_bus=self.event_bus,
            pdf_processor=self.pdf_processor,
            embedding=self.embedding,
            vector_store=self.vector_store,
        )

    def gamification_service(self) -> GamificationService:
        return GamificationService(
            uow=SqlAlchemyUnitOfWork(self.session_factory),
            event_bus=self.event_bus,
            cache=self.cache,
        )

    def search_service(self) -> SearchService:
        return SearchService(
            embedding=self.embedding,
            vector_store=self.vector_store,
            llm=self.llm,
            cache=self.cache,
            event_bus=self.event_bus,
            llm_daily_limit=self.settings.LLM_RATE_LIMIT_PER_DAY,
        )

    async def shutdown(self) -> None:
        await self.engine.dispose()
        logger.info("Container shut down")


def init_container(settings: Settings) -> Container:
    global _container
    _container = Container(settings)
    return _container


def get_container() -> Container:
    if _container is None:
        raise RuntimeError("Container not initialised. Call init_container() first.")
    return _container
