"""Routes for personal learning paths / book uploads."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, UploadFile, status

from app.api.deps import get_learning_service
from app.api.middleware.auth import get_current_user_id
from app.application.dto.learning import (
    LearningPathDetailResponse,
    LearningPathResponse,
    UploadBookRequest,
    ChunkResponse,
    ProgressResponse,
)
from app.application.learning.service import LearningService
from app.core.types import Difficulty

router = APIRouter(prefix="/learning-paths", tags=["Learning Paths"])

MAX_UPLOAD_SIZE = 50 * 1024 * 1024  # 50 MB


@router.post(
    "/upload",
    response_model=LearningPathDetailResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_book(
    file: UploadFile = File(...),
    name: str = Form(default=""),
    description: str = Form(default=""),
    difficulty: Difficulty = Form(default=Difficulty.MEDIUM),
    user_id: UUID = Depends(get_current_user_id),
    service: LearningService = Depends(get_learning_service),
):
    content = await file.read()
    if len(content) > MAX_UPLOAD_SIZE:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File too large. Maximum size is {MAX_UPLOAD_SIZE // (1024*1024)} MB.",
        )

    req = UploadBookRequest(name=name, description=description, difficulty=difficulty)
    return await service.upload_book(user_id, content, file.filename or "book.pdf", req)


@router.get("", response_model=list[LearningPathResponse])
async def list_learning_paths(
    user_id: UUID = Depends(get_current_user_id),
    service: LearningService = Depends(get_learning_service),
):
    return await service.list_learning_paths(user_id)


@router.get("/{module_id}", response_model=LearningPathDetailResponse)
async def get_learning_path(
    module_id: UUID,
    user_id: UUID = Depends(get_current_user_id),
    service: LearningService = Depends(get_learning_service),
):
    return await service.get_learning_path(user_id, module_id)


@router.get("/{module_id}/chunks", response_model=list[ChunkResponse])
async def list_learning_path_chunks(
    module_id: UUID,
    user_id: UUID = Depends(get_current_user_id),
    service: LearningService = Depends(get_learning_service),
):
    return await service.list_chunks(module_id, user_id)


@router.post("/{module_id}/chunks/{chunk_id}/complete", response_model=ProgressResponse)
async def complete_learning_path_chunk(
    module_id: UUID,
    chunk_id: UUID,
    user_id: UUID = Depends(get_current_user_id),
    service: LearningService = Depends(get_learning_service),
):
    return await service.complete_chunk(user_id, chunk_id)


@router.delete("/{module_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_learning_path(
    module_id: UUID,
    user_id: UUID = Depends(get_current_user_id),
    service: LearningService = Depends(get_learning_service),
):
    await service.delete_learning_path(user_id, module_id)
