from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    query: str = Field(min_length=1)
    top_k: int = Field(default=5, ge=1, le=20)


class AskRequest(BaseModel):
    question: str = Field(min_length=1)
    top_k: int = Field(default=5, ge=1, le=20)


class SearchSource(BaseModel):
    item_id: int
    title: str
    summary: str | None = None
    score: float
    item_type: str | None = None
    due_at: datetime | None = None
    metadata: dict[str, Any] | None = None


class RagAnswerResponse(BaseModel):
    answer: str
    sources: list[SearchSource]


class RebuildIndexResponse(BaseModel):
    indexed_count: int
