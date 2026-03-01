from __future__ import annotations

import logging
from uuid import UUID

from app.core.events.bus import EventBus
from app.core.exceptions import (
    EntityNotFoundError, ModuleLockedError, ValidationError,
)
from app.core.interfaces.embedding import EmbeddingService
from app.core.interfaces.pdf_processor import PdfProcessor
from app.core.interfaces.vector_store import VectorStore
from app.core.types import Difficulty, ProgressStatus, XPSource
from app.application.dto.learning import (
    ChunkResponse, CreateChunkRequest, CreateModuleRequest, CreateQuizRequest,
    CreateSubjectRequest, LearningPathDetailResponse, LearningPathResponse,
    ModuleResponse, ProgressResponse, QuizAttemptResponse,
    QuizResponse, ReviewResponse, SubmitQuizAnswerRequest, SubmitReviewRequest,
    SubjectResponse, UploadBookRequest,
)
from app.application.interfaces.unit_of_work import AbstractUnitOfWork
from app.domain.gamification.entities import XPLog
from app.domain.gamification.rules import get_xp_reward
from app.domain.learning.entities import (
    Chunk, Module, Quiz, QuizAttempt, ReviewSchedule, Subject, UserProgress,
)
from app.domain.learning.events import BookProcessed, QuizAttempted
from app.domain.learning.value_objects import UnlockCondition

logger = logging.getLogger(__name__)


class LearningService:
    def __init__(
        self,
        uow: AbstractUnitOfWork,
        event_bus: EventBus,
        pdf_processor: PdfProcessor | None = None,
        embedding: EmbeddingService | None = None,
        vector_store: VectorStore | None = None,
    ) -> None:
        self._uow = uow
        self._event_bus = event_bus
        self._pdf = pdf_processor
        self._embedding = embedding
        self._vector_store = vector_store

    # ── Subjects ─────────────────────────────────────────────

    async def list_subjects(self) -> list[SubjectResponse]:
        async with self._uow:
            subjects = await self._uow.subjects.get_active()
            return [SubjectResponse(
                id=s.id, name=s.name, description=s.description,
                icon_url=s.icon_url, order_index=s.order_index,
                is_active=s.is_active, created_at=s.created_at,
            ) for s in subjects]

    async def create_subject(self, req: CreateSubjectRequest) -> SubjectResponse:
        subject = Subject.create(name=req.name, description=req.description, order_index=req.order_index)
        if req.icon_url:
            subject.icon_url = req.icon_url
        async with self._uow:
            await self._uow.subjects.add(subject)
            await self._uow.commit()
        return SubjectResponse(
            id=subject.id, name=subject.name, description=subject.description,
            icon_url=subject.icon_url, order_index=subject.order_index,
            is_active=subject.is_active, created_at=subject.created_at,
        )

    # ── Modules ──────────────────────────────────────────────

    async def list_modules(self, subject_id: UUID, user_id: UUID | None = None) -> list[ModuleResponse]:
        async with self._uow:
            modules = await self._uow.modules.get_by_subject(subject_id)
            return [await self._build_module_response(m, user_id) for m in modules]

    async def create_module(self, subject_id: UUID, req: CreateModuleRequest) -> ModuleResponse:
        async with self._uow:
            subject = await self._uow.subjects.get_by_id(subject_id)
            if subject is None:
                raise EntityNotFoundError("Subject", str(subject_id))

            unlock = None
            if req.depends_on_module_id:
                dep = await self._uow.modules.get_by_id(req.depends_on_module_id)
                if dep is None:
                    raise EntityNotFoundError("Module (dependency)", str(req.depends_on_module_id))
                unlock = UnlockCondition(
                    depends_on_module_id=req.depends_on_module_id,
                    required_completion_percent=req.required_completion_percent,
                )

            module = Module.create(
                name=req.name, description=req.description, subject_id=subject_id,
                order_index=req.order_index, unlock_condition=unlock,
                difficulty=req.difficulty, estimated_minutes=req.estimated_minutes,
            )
            await self._uow.modules.add(module)
            await self._uow.commit()
        return await self._build_module_response(module, None)

    async def _build_module_response(self, m: Module, user_id: UUID | None) -> ModuleResponse:
        unlocked = True
        if m.unlock_condition and user_id:
            prev = await self._uow.progress.get_by_user_and_module(
                user_id, m.unlock_condition.depends_on_module_id)
            unlocked = m.can_unlock(prev.completion_percent if prev else 0)
        elif m.unlock_condition and not user_id:
            unlocked = m.order_index == 0

        return ModuleResponse(
            id=m.id, subject_id=m.subject_id, owner_id=m.owner_id,
            name=m.name, description=m.description, order_index=m.order_index,
            unlock_condition=m.unlock_condition.to_dict() if m.unlock_condition else None,
            estimated_minutes=m.estimated_minutes, difficulty=m.difficulty.value,
            is_active=m.is_active, is_unlocked=unlocked,
            is_personal=m.is_personal, created_at=m.created_at,
        )

    # ── Chunks ───────────────────────────────────────────────

    async def list_chunks(self, module_id: UUID, user_id: UUID | None = None) -> list[ChunkResponse]:
        async with self._uow:
            module = await self._uow.modules.get_by_id(module_id)
            if module is None:
                raise EntityNotFoundError("Module", str(module_id))
            chunks = await self._uow.chunks.get_by_module(module_id)
            results = []
            for c in chunks:
                completed = False
                if user_id:
                    prog = await self._uow.progress.get_by_user_and_chunk(user_id, c.id)
                    completed = prog is not None and prog.is_completed
                results.append(ChunkResponse(
                    id=c.id, module_id=c.module_id, title=c.title,
                    content=c.content, summary=c.summary,
                    key_points=c.key_points, order_index=c.order_index,
                    reading_time_seconds=c.reading_time_seconds, is_completed=completed,
                ))
            return results

    async def create_chunk(self, module_id: UUID, req: CreateChunkRequest) -> ChunkResponse:
        async with self._uow:
            module = await self._uow.modules.get_by_id(module_id)
            if module is None:
                raise EntityNotFoundError("Module", str(module_id))
            chunk = Chunk.create(
                module_id=module_id, title=req.title, content=req.content,
                summary=req.summary, key_points=req.key_points,
                order_index=req.order_index,
                reading_time_seconds=req.reading_time_seconds, metadata=req.metadata,
            )
            await self._uow.chunks.add(chunk)
            await self._uow.commit()
        return ChunkResponse(
            id=chunk.id, module_id=chunk.module_id, title=chunk.title,
            content=chunk.content, summary=chunk.summary,
            key_points=chunk.key_points, order_index=chunk.order_index,
            reading_time_seconds=chunk.reading_time_seconds,
        )

    # ── Chunk Completion (idempotent) ────────────────────────

    async def complete_chunk(self, user_id: UUID, chunk_id: UUID) -> ProgressResponse:
        async with self._uow:
            chunk = await self._uow.chunks.get_by_id(chunk_id)
            if chunk is None:
                raise EntityNotFoundError("Chunk", str(chunk_id))

            module = await self._uow.modules.get_by_id(chunk.module_id)
            if module is None:
                raise EntityNotFoundError("Module", str(chunk.module_id))

            if module.unlock_condition:
                prev = await self._uow.progress.get_by_user_and_module(
                    user_id, module.unlock_condition.depends_on_module_id)
                if not module.can_unlock(prev.completion_percent if prev else 0):
                    raise ModuleLockedError(str(module.id))

            chunk_progress = await self._uow.progress.get_by_user_and_chunk(user_id, chunk_id)

            if chunk_progress is not None and chunk_progress.is_completed:
                return await self._current_module_progress(user_id, chunk.module_id)

            total_chunks = await self._uow.chunks.count_by_module(chunk.module_id)
            completed_before = await self._uow.progress.get_completed_chunks_count(user_id, chunk.module_id)
            new_completed = completed_before + 1

            if chunk_progress is None:
                chunk_progress = UserProgress.start(user_id, chunk.module_id, chunk_id)
                await self._uow.progress.add(chunk_progress)
            chunk_progress.mark_chunk_completed(total_chunks, new_completed)
            await self._uow.progress.update(chunk_progress)

            module_progress = await self._uow.progress.get_by_user_and_module(user_id, chunk.module_id)
            if module_progress is None:
                module_progress = UserProgress.start(user_id, chunk.module_id)
                await self._uow.progress.add(module_progress)
            module_progress.completion_percent = (new_completed / total_chunks * 100) if total_chunks > 0 else 0
            if module_progress.completion_percent >= 100:
                module_progress.complete_module(module.subject_id)
            await self._uow.progress.update(module_progress)

            user = await self._uow.users.get_by_id(user_id)
            if user:
                xp = get_xp_reward(XPSource.CHUNK_COMPLETION)
                user.award_xp(xp)
                user.record_activity()
                await self._uow.users.update(user)
                await self._uow.xp_logs.add(XPLog.create(user_id, XPSource.CHUNK_COMPLETION, chunk_id))

            review = await self._uow.reviews.get_by_user_and_chunk(user_id, chunk_id)
            if review is None:
                review = ReviewSchedule.create(user_id, chunk_id)
                await self._uow.reviews.add(review)

            await self._uow.commit()

        all_events = chunk_progress.collect_events() + module_progress.collect_events()
        if user:
            all_events.extend(user.collect_events())
        await self._event_bus.publish_all(all_events)

        return ProgressResponse(
            module_id=chunk.module_id, status=module_progress.status.value,
            completion_percent=module_progress.completion_percent,
            mastery_score=module_progress.mastery_score,
            chunks_completed=new_completed, chunks_total=total_chunks,
            started_at=module_progress.started_at, completed_at=module_progress.completed_at,
        )

    async def _current_module_progress(self, user_id: UUID, module_id: UUID) -> ProgressResponse:
        """Return current progress without modifying anything (idempotent path)."""
        total = await self._uow.chunks.count_by_module(module_id)
        completed = await self._uow.progress.get_completed_chunks_count(user_id, module_id)
        mp = await self._uow.progress.get_by_user_and_module(user_id, module_id)
        return ProgressResponse(
            module_id=module_id,
            status=mp.status.value if mp else "not_started",
            completion_percent=mp.completion_percent if mp else 0,
            mastery_score=mp.mastery_score if mp else 0,
            chunks_completed=completed, chunks_total=total,
            started_at=mp.started_at if mp else None,
            completed_at=mp.completed_at if mp else None,
        )

    # ── Quizzes ──────────────────────────────────────────────

    async def list_quizzes(self, module_id: UUID) -> list[QuizResponse]:
        async with self._uow:
            module = await self._uow.modules.get_by_id(module_id)
            if module is None:
                raise EntityNotFoundError("Module", str(module_id))
            quizzes = await self._uow.quizzes.get_by_module(module_id)
            return [QuizResponse(
                id=q.id, module_id=q.module_id, chunk_id=q.chunk_id,
                question=q.question, question_type=q.question_type.value,
                options=q.options, difficulty=q.difficulty.value, xp_reward=q.xp_reward,
            ) for q in quizzes]

    async def create_quiz(self, module_id: UUID, req: CreateQuizRequest) -> QuizResponse:
        from uuid import uuid4
        async with self._uow:
            module = await self._uow.modules.get_by_id(module_id)
            if module is None:
                raise EntityNotFoundError("Module", str(module_id))
            if req.chunk_id:
                chunk = await self._uow.chunks.get_by_id(req.chunk_id)
                if chunk is None:
                    raise EntityNotFoundError("Chunk", str(req.chunk_id))

            quiz = Quiz(
                id=uuid4(), module_id=module_id, chunk_id=req.chunk_id,
                question=req.question, question_type=req.question_type,
                options=req.options, correct_answer=req.correct_answer,
                explanation=req.explanation, difficulty=req.difficulty,
                xp_reward=req.xp_reward,
            )
            await self._uow.quizzes.add(quiz)
            await self._uow.commit()
        return QuizResponse(
            id=quiz.id, module_id=quiz.module_id, chunk_id=quiz.chunk_id,
            question=quiz.question, question_type=quiz.question_type.value,
            options=quiz.options, difficulty=quiz.difficulty.value, xp_reward=quiz.xp_reward,
        )

    async def submit_quiz_answer(
        self, user_id: UUID, quiz_id: UUID, req: SubmitQuizAnswerRequest,
    ) -> QuizAttemptResponse:
        async with self._uow:
            quiz = await self._uow.quizzes.get_by_id(quiz_id)
            if quiz is None:
                raise EntityNotFoundError("Quiz", str(quiz_id))

            attempt = QuizAttempt.create(
                user_id=user_id, quiz=quiz,
                selected_answer=req.selected_answer,
                time_taken_seconds=req.time_taken_seconds,
            )
            await self._uow.quiz_attempts.add(attempt)

            xp_earned = 0
            user = await self._uow.users.get_by_id(user_id)
            if attempt.is_correct and user:
                xp_earned = get_xp_reward(XPSource.QUIZ)
                user.award_xp(xp_earned)
                user.record_activity()
                await self._uow.users.update(user)
                await self._uow.xp_logs.add(XPLog.create(user_id, XPSource.QUIZ, quiz_id))

            await self._uow.commit()

        event = QuizAttempted(
            user_id=user_id, quiz_id=quiz_id, module_id=quiz.module_id,
            is_correct=attempt.is_correct, time_taken_seconds=attempt.time_taken_seconds,
        )
        await self._event_bus.publish(event)
        if user:
            await self._event_bus.publish_all(user.collect_events())

        return QuizAttemptResponse(
            id=attempt.id, quiz_id=quiz.id,
            selected_answer=attempt.selected_answer, is_correct=attempt.is_correct,
            correct_answer=quiz.correct_answer, explanation=quiz.explanation,
            xp_earned=xp_earned, time_taken_seconds=attempt.time_taken_seconds,
        )

    # ── Progress ─────────────────────────────────────────────

    async def get_module_progress(self, user_id: UUID, module_id: UUID) -> ProgressResponse:
        async with self._uow:
            return await self._current_module_progress(user_id, module_id)

    # ── Reviews (Spaced Repetition) ──────────────────────────

    async def get_due_reviews(self, user_id: UUID) -> list[ReviewResponse]:
        async with self._uow:
            reviews = await self._uow.reviews.get_due_reviews(user_id)
            results = []
            for r in reviews:
                chunk = await self._uow.chunks.get_by_id(r.chunk_id)
                results.append(ReviewResponse(
                    id=r.id, chunk_id=r.chunk_id,
                    chunk_title=chunk.title if chunk else "",
                    ease_factor=r.ease_factor, interval_days=r.interval_days,
                    repetition_count=r.repetition_count,
                    next_review_date=r.next_review_date,
                ))
            return results

    async def submit_review(
        self, user_id: UUID, review_id: UUID, req: SubmitReviewRequest,
    ) -> ReviewResponse:
        async with self._uow:
            review = await self._uow.reviews.get_by_id(review_id)
            if review is None:
                raise EntityNotFoundError("ReviewSchedule", str(review_id))

            review.record_review(req.quality)
            await self._uow.reviews.update(review)

            user = await self._uow.users.get_by_id(user_id)
            if user:
                user.record_activity()
                await self._uow.users.update(user)

            chunk = await self._uow.chunks.get_by_id(review.chunk_id)
            await self._uow.commit()

        await self._event_bus.publish_all(review.collect_events())
        if user:
            await self._event_bus.publish_all(user.collect_events())

        return ReviewResponse(
            id=review.id, chunk_id=review.chunk_id,
            chunk_title=chunk.title if chunk else "",
            ease_factor=review.ease_factor, interval_days=review.interval_days,
            repetition_count=review.repetition_count,
            next_review_date=review.next_review_date,
        )

    # ── Personal Learning Paths (Book Upload) ────────────────

    async def upload_book(
        self, user_id: UUID, file_content: bytes, filename: str, req: UploadBookRequest,
    ) -> LearningPathDetailResponse:
        if self._pdf is None:
            raise ValidationError("PDF processing is not configured")

        text = await self._pdf.extract_text(file_content)
        if not text.strip():
            raise ValidationError("Could not extract text from the uploaded PDF")

        extracted = await self._pdf.chunk_text(text)
        if not extracted:
            raise ValidationError("PDF produced no content chunks")

        name = req.name or filename.rsplit(".", 1)[0]
        total_reading = sum(c.reading_time_seconds for c in extracted)

        module = Module.create(
            name=name, description=req.description, owner_id=user_id,
            difficulty=req.difficulty,
            estimated_minutes=max(1, total_reading // 60),
        )

        chunks = [
            Chunk.create(
                module_id=module.id, title=ec.title, content=ec.content,
                summary=ec.content[:200], key_points=ec.key_points,
                order_index=ec.order_index,
                reading_time_seconds=ec.reading_time_seconds,
                metadata={"source": filename},
            )
            for ec in extracted
        ]

        async with self._uow:
            await self._uow.modules.add(module)
            await self._uow.chunks.add_batch(chunks)
            await self._uow.commit()

        if self._embedding and self._vector_store:
            try:
                texts = [c.content for c in chunks]
                embeddings = await self._embedding.embed_batch(texts)
                ids = [str(c.id) for c in chunks]
                metadatas = [{"module_id": str(module.id), "owner_id": str(user_id), "source": filename}
                             for _ in chunks]
                await self._vector_store.add_documents(ids, embeddings, texts, metadatas)
            except Exception:
                logger.exception("Failed to index chunks in vector store (non-fatal)")

        await self._event_bus.publish(BookProcessed(
            user_id=user_id, module_id=module.id,
            filename=filename, chunks_created=len(chunks),
        ))

        return LearningPathDetailResponse(
            id=module.id, name=module.name, description=module.description,
            difficulty=module.difficulty.value,
            estimated_minutes=module.estimated_minutes,
            chunks_count=len(chunks), completion_percent=0.0,
            created_at=module.created_at,
            chunks=[ChunkResponse(
                id=c.id, module_id=c.module_id, title=c.title,
                content=c.content, summary=c.summary,
                key_points=c.key_points, order_index=c.order_index,
                reading_time_seconds=c.reading_time_seconds,
            ) for c in chunks],
        )

    async def list_learning_paths(self, user_id: UUID) -> list[LearningPathResponse]:
        async with self._uow:
            modules = await self._uow.modules.get_by_owner(user_id)
            results = []
            for m in modules:
                total = await self._uow.chunks.count_by_module(m.id)
                completed = await self._uow.progress.get_completed_chunks_count(user_id, m.id)
                pct = (completed / total * 100) if total > 0 else 0
                results.append(LearningPathResponse(
                    id=m.id, name=m.name, description=m.description,
                    difficulty=m.difficulty.value,
                    estimated_minutes=m.estimated_minutes,
                    chunks_count=total, completion_percent=pct,
                    created_at=m.created_at,
                ))
            return results

    async def get_learning_path(self, user_id: UUID, module_id: UUID) -> LearningPathDetailResponse:
        async with self._uow:
            module = await self._uow.modules.get_by_id(module_id)
            if module is None or module.owner_id != user_id:
                raise EntityNotFoundError("LearningPath", str(module_id))
            chunks = await self._uow.chunks.get_by_module(module_id)
            total = len(chunks)
            completed = await self._uow.progress.get_completed_chunks_count(user_id, module_id)
            pct = (completed / total * 100) if total > 0 else 0

            chunk_responses = []
            for c in chunks:
                prog = await self._uow.progress.get_by_user_and_chunk(user_id, c.id)
                chunk_responses.append(ChunkResponse(
                    id=c.id, module_id=c.module_id, title=c.title,
                    content=c.content, summary=c.summary,
                    key_points=c.key_points, order_index=c.order_index,
                    reading_time_seconds=c.reading_time_seconds,
                    is_completed=prog is not None and prog.is_completed,
                ))

            return LearningPathDetailResponse(
                id=module.id, name=module.name, description=module.description,
                difficulty=module.difficulty.value,
                estimated_minutes=module.estimated_minutes,
                chunks_count=total, completion_percent=pct,
                created_at=module.created_at, chunks=chunk_responses,
            )

    async def delete_learning_path(self, user_id: UUID, module_id: UUID) -> None:
        chunk_ids: list[str] = []
        async with self._uow:
            module = await self._uow.modules.get_by_id(module_id)
            if module is None or module.owner_id != user_id:
                raise EntityNotFoundError("LearningPath", str(module_id))
            chunks = await self._uow.chunks.get_by_module(module_id)
            chunk_ids = [str(c.id) for c in chunks]
            await self._uow.modules.delete(module_id)
            await self._uow.commit()

        if self._vector_store and chunk_ids:
            try:
                await self._vector_store.delete(chunk_ids)
            except Exception:
                logger.exception("Failed to remove chunks from vector store (non-fatal)")
