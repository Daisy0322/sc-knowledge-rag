"""API request / response schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from sc_knowledge_rag.domain.models import Citation


class AskRequest(BaseModel):
    message: str = Field(min_length=1, description="User question")
    mode: str | None = Field(default=None, description="hybrid | vector")


class AskResponse(BaseModel):
    answer: str
    citations: list[Citation]
    refused: bool
    retrieval_mode: str
    latency_ms: float
    sources: list[str]


class FeedbackRequest(BaseModel):
    question: str
    answer: str
    rating: Literal["up", "down"]
    comment: str = ""


class HealthResponse(BaseModel):
    status: str
    ollama: bool
    indexed_chunks: int
