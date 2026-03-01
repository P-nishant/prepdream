from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.gamification import router as gamification_router
from app.api.v1.learning_paths import router as learning_paths_router
from app.api.v1.progress import router as progress_router
from app.api.v1.reviews import router as reviews_router
from app.api.v1.search import router as search_router
from app.api.v1.subjects import router as subjects_router

api_router = APIRouter()

api_router.include_router(auth_router)
api_router.include_router(subjects_router)
api_router.include_router(progress_router)
api_router.include_router(search_router)
api_router.include_router(gamification_router)
api_router.include_router(reviews_router)
api_router.include_router(learning_paths_router)