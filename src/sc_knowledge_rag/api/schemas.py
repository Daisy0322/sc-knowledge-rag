"""API 请求 / 响应 schema。"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from sc_knowledge_rag.domain.models import Citation


class AskRequest(BaseModel):
    message: str = Field(min_length=1, description="用户问题")
    mode: str | None = Field(default=None, description="hybrid | vector")


class AskResponse(BaseModel):
    answer: str
    citations: list[Citation]
    refused: bool
    retrieval_mode: str
    latency_ms: float
    sources: list[str]
    gate_score: float | None = None


class FeedbackRequest(BaseModel):
    question: str
    answer: str
    rating: Literal["up", "down"]
    comment: str = ""


class HealthResponse(BaseModel):
    status: str
    ollama: bool
    indexed_chunks: int
