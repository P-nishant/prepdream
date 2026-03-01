from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.api.deps import get_learning_service
from app.api.middleware.auth import get_current_user_id, get_optional_user_id
from app.application.dto.learning import (
    ChunkResponse,
    CreateChunkRequest,
    CreateModuleRequest,
    CreateQuizRequest,
    CreateSubjectRequest,
    ModuleResponse,
    QuizResponse,
    SubjectResponse,
)
from app.application.learning.service import LearningService

router = APIRouter(prefix="/subjects", tags=["Subjects & Modules"])


@router.get("", response_model=list[SubjectResponse])
async def list_subjects(
    service: LearningService = Depends(get_learning_service),
):
    return await service.list_subjects()


@router.post("", response_model=SubjectResponse, status_code=status.HTTP_201_CREATED)
async def create_subject(
    req: CreateSubjectRequest,
    _user_id: UUID = Depends(get_current_user_id),
    service: LearningService = Depends(get_learning_service),
):
    return await service.create_subject(req)


@router.get("/{subject_id}/modules", response_model=list[ModuleResponse])
async def list_modules(
    subject_id: UUID,
    user_id: UUID | None = Depends(get_optional_user_id),
    service: LearningService = Depends(get_learning_service),
):
    return await service.list_modules(subject_id, user_id)


@router.post(
    "/{subject_id}/modules",
    response_model=ModuleResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_module(
    subject_id: UUID,
    req: CreateModuleRequest,
    _user_id: UUID = Depends(get_current_user_id),
    service: LearningService = Depends(get_learning_service),
):
    return await service.create_module(subject_id, req)


@router.get("/modules/{module_id}/chunks", response_model=list[ChunkResponse])
async def list_chunks(
    module_id: UUID,
    user_id: UUID | None = Depends(get_optional_user_id),
    service: LearningService = Depends(get_learning_service),
):
    return await service.list_chunks(module_id, user_id)


@router.post(
    "/modules/{module_id}/chunks",
    response_model=ChunkResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_chunk(
    module_id: UUID,
    req: CreateChunkRequest,
    _user_id: UUID = Depends(get_current_user_id),
    service: LearningService = Depends(get_learning_service),
):
    return await service.create_chunk(module_id, req)


@router.get("/modules/{module_id}/quizzes", response_model=list[QuizResponse])
async def list_quizzes(
    module_id: UUID,
    service: LearningService = Depends(get_learning_service),
):
    return await service.list_quizzes(module_id)


@router.post(
    "/modules/{module_id}/quizzes",
    response_model=QuizResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_quiz(
    module_id: UUID,
    req: CreateQuizRequest,
    _user_id: UUID = Depends(get_current_user_id),
    service: LearningService = Depends(get_learning_service),
):
    return await service.create_quiz(module_id, req)
