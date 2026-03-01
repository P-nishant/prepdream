from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import get_search_service
from app.api.middleware.auth import get_current_user_id
from app.application.dto.search import (
    ExplainRequest,
    ExplainResponse,
    SearchRequest,
    SearchResponse,
)
from app.application.search.service import SearchService
from app.core.exceptions import RateLimitExceededError

router = APIRouter(prefix="/search", tags=["Semantic Search"])


@router.post("", response_model=SearchResponse)
async def semantic_search(
    req: SearchRequest,
    user_id: UUID = Depends(get_current_user_id),
    service: SearchService = Depends(get_search_service),
):
    return await service.search(user_id, req)


@router.post("/explain", response_model=ExplainResponse)
async def explain(
    req: ExplainRequest,
    user_id: UUID = Depends(get_current_user_id),
    service: SearchService = Depends(get_search_service),
):
    try:
        return await service.explain(user_id, req)
    except RateLimitExceededError as exc:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=exc.message,
        ) from exc
