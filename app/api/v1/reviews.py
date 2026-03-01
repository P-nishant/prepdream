from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import get_learning_service
from app.api.middleware.auth import get_current_user_id
from app.application.dto.learning import ReviewResponse, SubmitReviewRequest
from app.application.learning.service import LearningService
from app.core.exceptions import EntityNotFoundError

router = APIRouter(prefix="/reviews", tags=["Spaced Repetition"])


@router.get("/due", response_model=list[ReviewResponse])
async def get_due_reviews(
    user_id: UUID = Depends(get_current_user_id),
    service: LearningService = Depends(get_learning_service),
):
    return await service.get_due_reviews(user_id)


@router.post("/{review_id}/complete", response_model=ReviewResponse)
async def complete_review(
    review_id: UUID,
    req: SubmitReviewRequest,
    user_id: UUID = Depends(get_current_user_id),
    service: LearningService = Depends(get_learning_service),
):
    try:
        return await service.submit_review(user_id, review_id, req)
    except EntityNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=exc.message,
        ) from exc
