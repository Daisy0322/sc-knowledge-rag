"""Domain models shared across services and API."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class DocumentChunk(BaseModel):
    """A searchable text unit with provenance metadata."""

    chunk_id: str
    text: str
    source: str
    section: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)


class Citation(BaseModel):
    """Evidence snippet returned to the caller."""

    id: int
    source: str
    snippet: str
    score: float


class AskResult(BaseModel):
    """RAG answer payload."""

    answer: str
    citations: list[Citation] = Field(default_factory=list)
    refused: bool = False
    retrieval_mode: str = "hybrid"
    latency_ms: float = 0.0
    sources: list[str] = Field(default_factory=list)


class FeedbackRecord(BaseModel):
    """User feedback for the flywheel."""

    question: str
    answer: str
    rating: Literal["up", "down"]
    comment: str = ""
