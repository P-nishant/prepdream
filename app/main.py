import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.api.middleware.request_id import RequestIdMiddleware
from app.api.middleware.session_throttle import SessionThrottleMiddleware
from app.api.v1.router import api_router
from app.config import get_settings
from app.container import get_container, init_container
from app.core.exceptions import DomainException

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)-30s | %(levelname)-7s | %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    container = init_container(settings)
    logger.info("Application started — %s", settings.APP_NAME)
    yield
    await container.shutdown()
    logger.info("Application shut down")


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.APP_NAME,
        version="1.0.0",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    app.add_middleware(RequestIdMiddleware)
    app.add_middleware(
        SessionThrottleMiddleware,
        max_session_minutes=settings.MAX_SESSION_MINUTES,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Global exception handler ─────────────────────────────

    @app.exception_handler(DomainException)
    async def domain_exception_handler(request: Request, exc: DomainException):
        status_map = {
            "NOT_FOUND": 404,
            "DUPLICATE": 409,
            "AUTH_ERROR": 401,
            "FORBIDDEN": 403,
            "VALIDATION_ERROR": 422,
            "MODULE_LOCKED": 403,
            "RATE_LIMIT": 429,
            "SESSION_THROTTLED": 429,
        }
        return JSONResponse(
            status_code=status_map.get(exc.code, 400),
            content={"detail": exc.message, "code": exc.code},
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        request_id = getattr(request.state, "request_id", "unknown")
        logger.exception("Unhandled exception [request_id=%s]", request_id)
        return JSONResponse(
            status_code=500,
            content={
                "detail": "An unexpected error occurred. Please try again later.",
                "code": "INTERNAL_ERROR",
                "request_id": request_id,
            },
        )

    # ── Routes ────────────────────────────────────────────────

    app.include_router(api_router, prefix=settings.API_V1_PREFIX)

    @app.get("/health")
    async def health():
        checks: dict[str, str] = {}
        try:
            container = get_container()
            async with container.session_factory() as session:
                await session.execute(text("SELECT 1"))
            checks["database"] = "healthy"
        except Exception as exc:
            checks["database"] = f"unhealthy: {exc}"

        try:
            container = get_container()
            count = await container.vector_store.count()
            checks["vector_store"] = f"healthy ({count} documents)"
        except Exception as exc:
            checks["vector_store"] = f"unhealthy: {exc}"

        all_healthy = all(v.startswith("healthy") for v in checks.values())
        return JSONResponse(
            status_code=200 if all_healthy else 503,
            content={
                "status": "healthy" if all_healthy else "degraded",
                "app": settings.APP_NAME,
                "version": "1.0.0",
                "checks": checks,
            },
        )

    return app


app = create_app()
