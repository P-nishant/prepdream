from __future__ import annotations

from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    subject_id: str | None = None
    module_id: str | None = None
    top_k: int = Field(default=5, ge=1, le=20)


class SearchResultResponse(BaseModel):
    chunk_id: str
    content: str
    score: float
    metadata: dict

    model_config = {"from_attributes": True}


class SearchResponse(BaseModel):
    query: str
    results: list[SearchResultResponse]
    total: int


class ExplainRequest(BaseModel):
    query: str = Field(..., min_length=1)
    context_chunk_ids: list[str] = Field(default_factory=list)


class ExplainResponse(BaseModel):
    explanation: str
    model_used: str
    chunks_used: int
