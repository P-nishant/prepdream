from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import get_learning_service
from app.api.middleware.auth import get_current_user_id
from app.application.dto.learning import (
    ProgressResponse,
    QuizAttemptResponse,
    SubmitQuizAnswerRequest,
)
from app.application.learning.service import LearningService
from app.core.exceptions import DomainException, EntityNotFoundError, ModuleLockedError

router = APIRouter(prefix="/progress", tags=["Progress"])


@router.post("/chunk/{chunk_id}/complete", response_model=ProgressResponse)
async def complete_chunk(
    chunk_id: UUID,
    user_id: UUID = Depends(get_current_user_id),
    service: LearningService = Depends(get_learning_service),
):
    try:
        return await service.complete_chunk(user_id, chunk_id)
    except ModuleLockedError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=exc.message) from exc
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=exc.message) from exc


@router.post("/quiz/{quiz_id}/attempt", response_model=QuizAttemptResponse)
async def submit_quiz(
    quiz_id: UUID,
    req: SubmitQuizAnswerRequest,
    user_id: UUID = Depends(get_current_user_id),
    service: LearningService = Depends(get_learning_service),
):
    try:
        return await service.submit_quiz_answer(user_id, quiz_id, req)
    except EntityNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=exc.message) from exc


@router.get("/module/{module_id}", response_model=ProgressResponse)
async def get_module_progress(
    module_id: UUID,
    user_id: UUID = Depends(get_current_user_id),
    service: LearningService = Depends(get_learning_service),
):
    return await service.get_module_progress(user_id, module_id)
