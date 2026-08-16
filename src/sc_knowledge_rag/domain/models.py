"""跨服务与 API 共用的领域模型。"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class DocumentChunk(BaseModel):
    """带溯源元数据的可检索文本块。"""

    chunk_id: str
    text: str
    source: str
    section: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)


class Citation(BaseModel):
    """返回给调用方的证据片段。"""

    id: int
    source: str
    snippet: str
    score: float


class AskResult(BaseModel):
    """RAG 回答载荷。"""

    answer: str
    citations: list[Citation] = Field(default_factory=list)
    refused: bool = False
    retrieval_mode: str = "hybrid"
    latency_ms: float = 0.0
    sources: list[str] = Field(default_factory=list)
    gate_score: float | None = None


class FeedbackRecord(BaseModel):
    """飞轮用的用户反馈。"""

    question: str
    answer: str
    rating: Literal["up", "down"]
    comment: str = ""
