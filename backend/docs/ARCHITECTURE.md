# Application Architecture

> Clean Architecture (Onion Architecture) with domain-driven design, event-driven side effects, and dependency inversion throughout.

---

## Folder Structure

```
app/
├── main.py                          # FastAPI app factory + lifespan
├── config.py                        # Environment settings (Pydantic)
├── container.py                     # Dependency injection wiring
│
├── core/                            # Layer 1: Innermost -- pure abstractions
│   ├── types.py                     #   Enums, type aliases
│   ├── exceptions.py                #   Domain exception hierarchy
│   ├── security.py                  #   Password hashing, JWT tokens
│   ├── events/
│   │   ├── base.py                  #   DomainEvent, AggregateRoot
│   │   └── bus.py                   #   EventBus (subscribe/publish)
│   └── interfaces/
│       ├── repository.py            #   Repository[T] ABC
│       ├── unit_of_work.py          #   UnitOfWork ABC
│       ├── llm.py                   #   LLMService ABC
│       ├── embedding.py             #   EmbeddingService ABC
│       ├── pdf_processor.py         #   PdfProcessor ABC
│       ├── vector_store.py          #   VectorStore ABC
│       └── cache.py                 #   CacheService ABC
│
├── domain/                          # Layer 2: Business rules -- pure Python
│   ├── learning/
│   │   ├── entities.py              #   Subject, Module, Chunk, Quiz, ReviewSchedule, etc.
│   │   ├── value_objects.py         #   UnlockCondition, MasteryScore
│   │   ├── events.py                #   ChunkCompleted, QuizAttempted, ModuleCompleted, etc.
│   │   └── repository.py            #   Repository interfaces (abstract)
│   ├── user/
│   │   ├── entities.py              #   User (auth + streak + XP logic)
│   │   ├── value_objects.py         #   Email, DisplayName validation
│   │   ├── events.py                #   UserRegistered, StreakUpdated, StreakBroken
│   │   └── repository.py            #   UserRepository interface
│   ├── gamification/
│   │   ├── entities.py              #   XPLog, Achievement, UserAchievement, StreakLog
│   │   ├── value_objects.py         #   (reserved)
│   │   ├── events.py                #   XPAwarded, LeveledUp, AchievementUnlocked
│   │   ├── rules.py                 #   XP rewards table, leveling formula, achievement conditions
│   │   └── repository.py            #   Gamification repo interfaces
│   └── search/
│       ├── entities.py              #   SearchResult
│       ├── events.py                #   SearchPerformed, DocumentsIndexed
│       └── repository.py            #   (reserved)
│
├── application/                     # Layer 3: Use-case orchestration
│   ├── learning/
│   │   └── service.py               #   LearningService (chunks, quizzes, reviews, upload)
│   ├── user/
│   │   └── service.py               #   UserService (register, login, profile)
│   ├── gamification/
│   │   └── service.py               #   GamificationService (dashboard, achievements)
│   ├── search/
│   │   └── service.py               #   SearchService (semantic search + RAG)
│   ├── dto/
│   │   ├── learning.py              #   Request/Response models for learning endpoints
│   │   ├── user.py                  #   RegisterRequest, LoginRequest, UserResponse
│   │   ├── gamification.py          #   Dashboard DTOs
│   │   └── search.py                #   Search DTOs
│   └── interfaces/
│       └── unit_of_work.py          #   AbstractUnitOfWork (typed repository properties)
│
├── infrastructure/                  # Layer 4: Real-world implementations
│   ├── database/
│   │   ├── session.py               #   create_engine(), create_session_factory()
│   │   ├── unit_of_work.py          #   SqlAlchemyUnitOfWork
│   │   ├── models/
│   │   │   ├── base.py              #   Base, TimestampMixin, UUIDPrimaryKeyMixin
│   │   │   ├── __init__.py          #   Model registry (imports all models)
│   │   │   ├── user.py              #   UserModel
│   │   │   ├── learning.py          #   SubjectModel, ModuleModel, ChunkModel, QuizModel, etc.
│   │   │   └── gamification.py      #   XPLogModel, AchievementModel, etc.
│   │   └── repositories/
│   │       ├── user.py              #   SqlAlchemyUserRepository
│   │       ├── learning.py          #   SqlAlchemyChunkRepository, SqlAlchemyQuizRepository, etc.
│   │       └── gamification.py      #   SqlAlchemyXPLogRepository, etc.
│   ├── ai/
│   │   ├── pdf_processor.py         #   LocalPdfProcessor (PyMuPDF)
│   │   ├── local_llm.py            #   OllamaLLMService
│   │   └── local_embedding.py      #   LocalEmbeddingService (sentence-transformers)
│   ├── vector_store/
│   │   └── chroma_store.py          #   ChromaVectorStore
│   ├── cache/
│   │   ├── memory_cache.py          #   InMemoryCacheService
│   │   └── redis_cache.py           #   RedisCacheService
│   └── event_handlers/
│       ├── gamification_handler.py  #   Reacts to events -> updates leaderboard cache
│       └── analytics_handler.py     #   Reacts to events -> structured logging
│
└── api/                             # Layer 5: HTTP layer -- outermost
    ├── deps.py                      #   FastAPI dependency injection helpers
    ├── v1/
    │   ├── router.py                #   Combines all route modules
    │   ├── auth.py                  #   /auth/register, /auth/login
    │   ├── subjects.py              #   /subjects CRUD
    │   ├── learning_paths.py        #   /learning-paths upload + list
    │   ├── progress.py              #   /progress tracking
    │   ├── reviews.py               #   /reviews spaced repetition
    │   ├── search.py                #   /search semantic search
    │   └── gamification.py          #   /gamification dashboard
    └── middleware/
        ├── auth.py                  #   JWT authentication
        ├── request_id.py            #   Request ID tracing
        └── session_throttle.py      #   Study session time limits
```

---

## Layered Architecture

Each layer can only import from layers **inside** it. Never outward.

```mermaid
flowchart TB
    subgraph outermost [Layer 5: API]
        API["api/\nFastAPI routes, middleware\nHTTP in/out"]
    end
    subgraph infra [Layer 4: Infrastructure]
        INFRA["infrastructure/\nSQLAlchemy, Ollama, S3, Redis\nConcrete implementations"]
    end
    subgraph app [Layer 3: Application]
        APP["application/\nUse-case orchestration\nService classes, DTOs"]
    end
    subgraph dom [Layer 2: Domain]
        DOM["domain/\nBusiness rules, entities\nPure Python, no framework"]
    end
    subgraph core [Layer 1: Core]
        CORE["core/\nInterfaces, events, types\nZero business logic"]
    end

    API --> APP
    API --> INFRA
    INFRA --> APP
    INFRA --> DOM
    INFRA --> CORE
    APP --> DOM
    APP --> CORE
    DOM --> CORE
```

**Import rules:**

| Layer | Can import from | Cannot import from |
|-------|----------------|-------------------|
| `core/` | Nothing | Everything else |
| `domain/` | `core/` | `application/`, `infrastructure/`, `api/` |
| `application/` | `core/`, `domain/` | `infrastructure/`, `api/` |
| `infrastructure/` | `core/`, `domain/`, `application/` | `api/` |
| `api/` | All layers | -- |

---

## Layer Details

### Layer 1: `core/` -- The Kernel

Contains building blocks that all other layers use. Has zero business logic and zero external dependencies.

**What lives here:**

| File | Purpose | Example |
|------|---------|---------|
| `types.py` | Shared enums and type aliases | `Difficulty.EASY`, `QuestionType.MCQ`, `XPSource.QUIZ` |
| `exceptions.py` | Exception hierarchy | `EntityNotFoundError` -> mapped to HTTP 404 by API layer |
| `security.py` | Auth utilities | `PasswordHasher.hash()`, `TokenService.create_access_token()` |
| `events/base.py` | Event infrastructure | `DomainEvent` (immutable base), `AggregateRoot` (collects events) |
| `events/bus.py` | Event dispatch | `EventBus.subscribe()`, `EventBus.publish()` |
| `interfaces/*.py` | Abstract contracts | `Repository[T]`, `LLMService`, `PdfProcessor`, `CacheService` |

**Key design**: every interface in `core/interfaces/` has exactly one job. The `Repository[T]` base provides `get_by_id`, `add`, `update`, `delete`, `list_all`. Domain repositories extend it with domain-specific queries.

---

### Layer 2: `domain/` -- Business Rules

Pure Python classes. No SQLAlchemy, no FastAPI, no HTTP. Can be tested with zero infrastructure.

**Each subdomain contains:**

| File | Contains | Rule |
|------|----------|------|
| `entities.py` | Business objects with **behavior** | Methods encode business rules: `Quiz.check_answer()`, `ReviewSchedule.record_review()` |
| `value_objects.py` | Immutable data with **validation** | `UnlockCondition.is_satisfied()`, `MasteryScore` composite calculation |
| `events.py` | Domain events -- **things that happened** | `ChunkCompleted`, `QuizAttempted` -- immutable dataclasses |
| `repository.py` | Repository **interfaces** (abstract) | `ChunkRepository.get_by_module()` -- says WHAT queries exist, not HOW |
| `rules.py` | Pure business rules | XP rewards table, leveling formula, achievement conditions |

**Critical distinction -- entities have behavior, they are not just data bags:**

```python
# domain/learning/entities.py -- ReviewSchedule
def record_review(self, quality: int) -> None:
    """SM-2 spaced repetition algorithm. Pure math, no database."""
    if quality >= 3:
        if self.repetition_count == 0:
            self.interval_days = 1
        elif self.repetition_count == 1:
            self.interval_days = 3
        else:
            self.interval_days = round(self.interval_days * self.ease_factor)
        self.ease_factor = max(1.3, self.ease_factor + 0.1 - (5 - quality) * 0.08 ...)
        self.repetition_count += 1
    else:
        self.repetition_count = 0
        self.interval_days = 1

    self.next_review_date = date.today() + timedelta(days=self.interval_days)
    self._record_event(ReviewCompleted(user_id=self.user_id, ...))
```

Notice: after running its business logic, the entity **records a domain event**. It doesn't publish it -- just holds it. The application layer publishes after commit.

---

### Layer 3: `application/` -- Use-Case Orchestration

This is where `domain/` and `application/` differ:

- **`domain/`** = WHAT the rules are (a quiz answer is correct if it matches)
- **`application/`** = HOW to run a use case end-to-end (load quiz, check answer, save attempt, award XP, update progress, commit, publish events)

**Each subdomain contains:**

| File | Contains | Example |
|------|----------|---------|
| `service.py` | Use-case methods | `LearningService.complete_chunk()` -- coordinates 6+ domain objects |
| `dto/*.py` | Data Transfer Objects (Pydantic) | `CreateQuizRequest`, `QuizResponse` -- shapes of data in/out |
| `interfaces/unit_of_work.py` | Typed UoW contract | Lists all repositories: `self.users`, `self.chunks`, `self.quizzes` |

**Key pattern -- the service method:**

```python
# application/learning/service.py
async def complete_chunk(self, user_id, chunk_id) -> ProgressResponse:
    async with self._uow:                           # 1. Open transaction
        chunk = await self._uow.chunks.get_by_id()  # 2. Load entities
        module = await self._uow.modules.get_by_id()
        # ... check unlock conditions ...            # 3. Run domain rules
        chunk_progress.mark_chunk_completed()         # 4. Domain logic (records event)
        module_progress.completion_percent = ...      # 5. More domain logic
        user.award_xp(xp)                            # 6. XP logic (may record LeveledUp)
        review = ReviewSchedule.create(user_id, ...)  # 7. Create spaced rep schedule
        await self._uow.commit()                      # 8. Commit all writes atomically

    await self._event_bus.publish_all(all_events)     # 9. Publish events AFTER commit
    return ProgressResponse(...)                       # 10. Return DTO
```

**Why events are published AFTER commit**: if the database write fails and rolls back, we don't want side effects (leaderboard updates, analytics logs) to fire. Events only publish when the write is confirmed.

---

### Layer 4: `infrastructure/` -- Real-World Implementations

Provides concrete implementations of every abstract interface. This is the only layer that touches external systems.

| Subfolder | Implements | Technology |
|-----------|-----------|------------|
| `database/models/` | ORM table definitions | SQLAlchemy mapped classes |
| `database/repositories/` | `Repository[T]` interfaces | SQLAlchemy async queries |
| `database/unit_of_work.py` | `AbstractUnitOfWork` | Single SQLAlchemy session shared across repos |
| `database/session.py` | Engine + session factory | `asyncpg` driver |
| `ai/pdf_processor.py` | `PdfProcessor` | PyMuPDF |
| `ai/local_llm.py` | `LLMService` | Ollama HTTP API |
| `ai/local_embedding.py` | `EmbeddingService` | sentence-transformers |
| `vector_store/chroma_store.py` | `VectorStore` | ChromaDB |
| `cache/memory_cache.py` | `CacheService` | Python dict |
| `cache/redis_cache.py` | `CacheService` | Redis |
| `event_handlers/` | Event subscribers | React to domain events |

**Swapping implementations requires changing ONE line in `container.py`:**

```python
# To switch from Ollama to OpenAI:
# Before:
self.llm = OllamaLLMService(base_url=..., model_name=...)
# After:
self.llm = OpenAILLMService(api_key=..., model_name=...)

# Zero changes in domain, application, or API code.
```

---

### Layer 5: `api/` -- HTTP Surface

Thinnest possible layer. Receives HTTP, calls a service, returns JSON. No business logic.

```python
# api/v1/auth.py -- a typical route
@router.post("/auth/register")
async def register(
    req: RegisterRequest,
    user_service: UserService = Depends(get_user_service),
):
    return await user_service.register(req)
```

The route doesn't validate passwords (DTO does that), doesn't hash passwords (service does that), doesn't write to the database (repository does that). It just connects HTTP to the service.

---

## Container: The Wiring

`container.py` is the composition root. It creates all concrete instances and injects them into services.

```mermaid
flowchart LR
    subgraph container [container.py]
        Engine["SQLAlchemy Engine"]
        SessionFactory["Session Factory"]
        PDF["LocalPdfProcessor"]
        LLM["OllamaLLMService"]
        Embed["LocalEmbeddingService"]
        Vector["ChromaVectorStore"]
        Cache["InMemoryCacheService"]
        Bus["EventBus"]
    end

    subgraph services [Service Factory Methods]
        LS["learning_service()"]
        US["user_service()"]
        GS["gamification_service()"]
        SS["search_service()"]
    end

    SessionFactory --> LS
    Bus --> LS
    PDF --> LS
    Embed --> LS
    Vector --> LS

    SessionFactory --> US
    Bus --> US
    Cache --> US

    SessionFactory --> GS
    Bus --> GS
    Cache --> GS

    Embed --> SS
    Vector --> SS
    LLM --> SS
    Cache --> SS
    Bus --> SS
```

Each service call creates a **fresh UnitOfWork** so every API request gets its own database transaction.

---

## Startup Flow

```mermaid
sequenceDiagram
    participant UV as Uvicorn
    participant Main as main.py
    participant Container as container.py
    participant Bus as EventBus
    participant Handlers as Event Handlers

    UV->>Main: Start application
    Main->>Main: create_app()
    Main->>Main: Add middleware (CORS, RequestID, SessionThrottle)
    Main->>Main: Register exception handlers
    Main->>Main: Include API router
    Note over Main: lifespan context manager starts
    Main->>Container: init_container(settings)
    Container->>Container: Create engine + session factory
    Container->>Container: Create AI services (LLM, embedding, PDF)
    Container->>Container: Create vector store + cache
    Container->>Bus: Create EventBus
    Container->>Handlers: Create GamificationEventHandler
    Container->>Handlers: Create AnalyticsEventHandler
    Container->>Bus: Subscribe handlers to events
    Note over Bus: ChunkCompleted -> [gamification, analytics]
    Note over Bus: QuizAttempted -> [gamification, analytics]
    Note over Bus: ModuleCompleted -> [gamification, analytics]
    Note over Bus: StreakUpdated -> [gamification, analytics]
    Note over Bus: ReviewCompleted -> [gamification, analytics]
    Note over Bus: UserRegistered -> [analytics]
    Note over Bus: SearchPerformed -> [analytics]
    Note over Bus: StreakBroken -> [analytics]
    Container-->>Main: Container ready
    Main-->>UV: App ready, accepting requests
```

---

## Event System Deep Dive

The event system decouples "something happened" from "react to it." This is the most important architectural pattern in the codebase.

### Why Events?

Without events, `complete_chunk()` would need to:
1. Update progress
2. Award XP
3. Update leaderboard cache
4. Log analytics
5. Check achievements
6. Send notifications (future)

That's 6 responsibilities in one method. With events, `complete_chunk()` does its core job (update progress, award XP) and fires an event. Other systems react independently.

### Event Lifecycle

```mermaid
sequenceDiagram
    participant Entity as Domain Entity
    participant Service as Application Service
    participant UoW as Unit of Work
    participant DB as PostgreSQL
    participant Bus as EventBus
    participant Gamification as GamificationHandler
    participant Analytics as AnalyticsHandler

    Note over Entity: Step 1: Entity records event internally
    Entity->>Entity: self._record_event(ChunkCompleted(...))
    Note over Entity: Event is NOT published yet.<br/>Just stored in entity._pending_events[]

    Note over Service: Step 2: Service commits the transaction
    Service->>UoW: await self._uow.commit()
    UoW->>DB: COMMIT
    DB-->>UoW: OK

    Note over Service: Step 3: Service collects events from entities
    Service->>Entity: entity.collect_events()
    Entity-->>Service: [ChunkCompleted, ...]

    Note over Service: Step 4: Service publishes AFTER successful commit
    Service->>Bus: await self._event_bus.publish_all(events)

    Note over Bus: Step 5: Bus dispatches to all subscribers
    Bus->>Gamification: await on_chunk_completed(event)
    Gamification->>Gamification: Increment leaderboard cache
    Bus->>Analytics: await on_chunk_completed(event)
    Analytics->>Analytics: Log structured analytics entry
```

### Why Publish AFTER Commit?

```
                    ┌─ DB commit succeeds ─── publish events ✓
Service commits ────┤
                    └─ DB commit fails ────── rollback, NO events published ✓
```

If we published events before commit and the commit failed, the leaderboard would show XP the student never actually earned. Publishing after commit guarantees consistency.

### All Domain Events

**Learning Events** (defined in `domain/learning/events.py`):

| Event | Fired When | Data |
|-------|-----------|------|
| `ChunkCompleted` | Student finishes reading a chunk | `user_id`, `chunk_id`, `module_id` |
| `QuizAttempted` | Student answers a quiz | `user_id`, `quiz_id`, `module_id`, `is_correct`, `time_taken_seconds` |
| `ModuleCompleted` | All chunks in a module finished | `user_id`, `module_id`, `subject_id`, `completion_percent` |
| `ModuleUnlocked` | Student meets unlock criteria | `user_id`, `module_id` |
| `ReviewDue` | Spaced repetition review is due | `user_id`, `chunk_id`, `review_count` |
| `ReviewCompleted` | Student completes a review | `user_id`, `chunk_id`, `quality` (0-5) |
| `BookProcessed` | PDF ingestion finished | `user_id`, `module_id`, `filename`, `chunks_created` |

**User Events** (defined in `domain/user/events.py`):

| Event | Fired When | Data |
|-------|-----------|------|
| `UserRegistered` | New account created | `user_id`, `email` |
| `UserLoggedIn` | Successful login | `user_id` |
| `UserProfileUpdated` | Profile changed | `user_id` |
| `StreakUpdated` | Daily streak incremented | `user_id`, `new_streak` |
| `StreakBroken` | Streak reset (missed a day) | `user_id`, `previous_streak` |
| `StreakFreezeUsed` | Streak saved by freeze | `user_id`, `streak_preserved` |

**Gamification Events** (defined in `domain/gamification/events.py`):

| Event | Fired When | Data |
|-------|-----------|------|
| `XPAwarded` | XP granted to student | `user_id`, `amount`, `source`, `reference_id` |
| `LeveledUp` | Student reaches new level | `user_id`, `old_level`, `new_level` |
| `AchievementUnlocked` | Achievement criteria met | `user_id`, `achievement_id`, `achievement_name` |

**Search Events** (defined in `domain/search/events.py`):

| Event | Fired When | Data |
|-------|-----------|------|
| `SearchPerformed` | Student runs a search | `user_id`, `query`, `results_count` |
| `DocumentsIndexed` | Documents added to vector store | `document_count`, `source` |

### Event Subscription Map

Configured in `container.py._register_event_handlers()`:

```mermaid
flowchart LR
    subgraph events [Domain Events]
        CC[ChunkCompleted]
        QA[QuizAttempted]
        MC[ModuleCompleted]
        SU[StreakUpdated]
        RC[ReviewCompleted]
        UR[UserRegistered]
        SB[StreakBroken]
        SP[SearchPerformed]
    end

    subgraph handlers [Event Handlers]
        GH[GamificationHandler\n- updates leaderboard cache]
        AH[AnalyticsHandler\n- structured logging]
    end

    CC --> GH
    CC --> AH
    QA --> GH
    QA --> AH
    MC --> GH
    MC --> AH
    SU --> GH
    SU --> AH
    RC --> GH
    RC --> AH
    UR --> AH
    SB --> AH
    SP --> AH
```

### How Entities Record Events

Entities that extend `AggregateRoot` can record events during their business logic:

```python
# core/events/base.py
class AggregateRoot:
    def __init__(self):
        self._pending_events: list[DomainEvent] = []

    def _record_event(self, event: DomainEvent) -> None:
        self._pending_events.append(event)

    def collect_events(self) -> list[DomainEvent]:
        events = self._pending_events.copy()
        self._pending_events.clear()
        return events
```

Example -- `User.award_xp()` records a `LeveledUp` event only if the level actually changed:

```python
# domain/user/entities.py
def award_xp(self, amount: int) -> int:
    old_level = self.level
    self.total_xp += amount
    new_level = self._calculate_level()
    self.level = new_level
    if new_level > old_level:
        self._record_event(LeveledUp(user_id=self.id, old_level=old_level, new_level=new_level))
    return new_level
```

The event sits in `user._pending_events` until the service calls `user.collect_events()` after commit.

### Event Bus Internals

```python
# core/events/bus.py
class EventBus:
    def __init__(self):
        self._handlers: dict[Type[DomainEvent], list[EventHandler]] = defaultdict(list)

    def subscribe(self, event_type, handler):
        self._handlers[event_type].append(handler)

    async def publish(self, event):
        for handler in self._handlers.get(type(event), []):
            try:
                await handler(event)
            except Exception:
                logger.exception("Handler failed for %s", type(event).__name__)
```

- One event can have multiple subscribers (fan-out)
- Handlers run sequentially within a single publish call
- A failing handler is logged but does NOT crash the request -- other handlers still run
- Currently in-process and async. Can be swapped for Kafka/RabbitMQ in the future

---

## Complete Request Flow: Student Completes a Chunk

This traces the full path of a real request through every layer.

```mermaid
sequenceDiagram
    participant Student as Student Browser
    participant Route as api/v1/progress.py
    participant Deps as api/deps.py
    participant Container as container.py
    participant Service as application/learning/service.py
    participant UoW as SqlAlchemyUnitOfWork
    participant ChunkRepo as SqlAlchemyChunkRepository
    participant Chunk as domain: Chunk entity
    participant Module as domain: Module entity
    participant User as domain: User entity
    participant Progress as domain: UserProgress entity
    participant Review as domain: ReviewSchedule entity
    participant DB as PostgreSQL
    participant Bus as EventBus
    participant GamHandler as GamificationHandler
    participant AnalHandler as AnalyticsHandler

    Student->>Route: POST /api/v1/chunks/{id}/complete

    Note over Route: Layer 5: API
    Route->>Deps: get_learning_service()
    Deps->>Container: container.learning_service()
    Container-->>Deps: LearningService(uow, event_bus, ...)
    Deps-->>Route: service instance

    Route->>Service: service.complete_chunk(user_id, chunk_id)

    Note over Service: Layer 3: Application
    Service->>UoW: async with self._uow

    Note over UoW: Layer 4: Infrastructure
    UoW->>UoW: Create AsyncSession
    UoW->>UoW: Create all SqlAlchemy repositories (sharing session)

    Service->>ChunkRepo: await self._uow.chunks.get_by_id(chunk_id)
    ChunkRepo->>DB: SELECT * FROM chunks WHERE id = ...
    DB-->>ChunkRepo: Row data
    ChunkRepo-->>Service: Chunk entity

    Note over Service: Check module unlock condition
    Service->>UoW: await self._uow.modules.get_by_id(chunk.module_id)
    Note over Service: Module.can_unlock() -- Layer 2: Domain rule

    Note over Service: Update chunk progress
    Service->>Progress: UserProgress.start(user_id, module_id, chunk_id)
    Note over Progress: Layer 2: Domain entity created
    Service->>Progress: progress.mark_chunk_completed(total, completed)
    Note over Progress: Records ChunkCompleted event internally

    Note over Service: Update module progress
    Service->>Module: module_progress.completion_percent = ...
    Note over Service: If 100% -> module_progress.complete_module()
    Note over Module: Records ModuleCompleted event internally

    Note over Service: Award XP
    Service->>User: user.award_xp(xp_amount)
    Note over User: Adds XP, recalculates level
    Note over User: If leveled up -> records LeveledUp event internally

    Note over Service: Create spaced repetition schedule
    Service->>Review: ReviewSchedule.create(user_id, chunk_id)
    Note over Review: next_review_date = tomorrow

    Note over Service: Commit all writes
    Service->>UoW: await self._uow.commit()
    UoW->>DB: COMMIT (all inserts/updates in one transaction)
    DB-->>UoW: OK

    Note over Service: Collect and publish events AFTER commit
    Service->>Progress: progress.collect_events()
    Progress-->>Service: [ChunkCompleted]
    Service->>Module: module_progress.collect_events()
    Module-->>Service: [ModuleCompleted] (if applicable)
    Service->>User: user.collect_events()
    User-->>Service: [StreakUpdated, LeveledUp] (if applicable)

    Service->>Bus: await event_bus.publish_all(all_events)

    Note over Bus: Fan out to subscribers
    Bus->>GamHandler: on_chunk_completed(event)
    GamHandler->>GamHandler: Increment leaderboard in cache
    Bus->>AnalHandler: on_chunk_completed(event)
    AnalHandler->>AnalHandler: Log: ANALYTICS | chunk_completed | {...}

    Service-->>Route: ProgressResponse(module_id, status, completion_percent, ...)
    Route-->>Student: HTTP 200 JSON response
```

---

## Unit of Work Pattern

The Unit of Work ensures all database writes within a use case are **atomic** -- either everything commits or everything rolls back.

```mermaid
flowchart TD
    subgraph uow [Unit of Work Boundary]
        Session["Single AsyncSession"]
        R1["ChunkRepository"]
        R2["ModuleRepository"]
        R3["UserRepository"]
        R4["ProgressRepository"]
        R5["ReviewRepository"]
        R6["XPLogRepository"]
    end

    Session --> R1
    Session --> R2
    Session --> R3
    Session --> R4
    Session --> R5
    Session --> R6

    R1 --> DB[(PostgreSQL)]
    R2 --> DB
    R3 --> DB
    R4 --> DB
    R5 --> DB
    R6 --> DB
```

All six repositories share the **same database session**. When the service calls `commit()`, all writes from all repositories are committed together. If any fails, all roll back.

```python
# How it works in code:
async with self._uow:                    # Opens session
    await self._uow.chunks.get_by_id()   # Uses shared session
    await self._uow.progress.add(...)    # Uses same session
    await self._uow.users.update(...)    # Uses same session
    await self._uow.xp_logs.add(...)     # Uses same session
    await self._uow.commit()             # One COMMIT for everything
# Session auto-closes on exit. Rolls back on exception.
```

---

## Dependency Inversion in Practice

The application layer never knows what database or LLM it's using:

```mermaid
flowchart LR
    subgraph app [Application Layer]
        LS["LearningService"]
    end

    subgraph interfaces [Interfaces -- defined in core/domain]
        UoW["AbstractUnitOfWork"]
        PDF["PdfProcessor"]
        Emb["EmbeddingService"]
        VS["VectorStore"]
    end

    subgraph infra [Infrastructure -- concrete implementations]
        SQLA["SqlAlchemyUnitOfWork"]
        PyMU["LocalPdfProcessor\n(PyMuPDF)"]
        ST["LocalEmbeddingService\n(sentence-transformers)"]
        Chroma["ChromaVectorStore"]
    end

    LS --> UoW
    LS --> PDF
    LS --> Emb
    LS --> VS

    SQLA -.->|implements| UoW
    PyMU -.->|implements| PDF
    ST -.->|implements| Emb
    Chroma -.->|implements| VS
```

`LearningService` depends on **interfaces** (dashed arrows). `container.py` injects **implementations** at startup. To swap Ollama for OpenAI, change one line in `container.py` -- zero changes anywhere else.
