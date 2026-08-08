"""RAG orchestration: retrieve → augment → generate / refuse."""

from __future__ import annotations

import time
from collections.abc import Iterator

from sc_knowledge_rag.adapters.llm.ollama_client import OllamaClient
from sc_knowledge_rag.core.config import Settings
from sc_knowledge_rag.core.logging import get_logger
from sc_knowledge_rag.domain.models import AskResult, Citation
from sc_knowledge_rag.services.retrieval_service import RetrievalService

logger = get_logger(__name__)

SYSTEM_PROMPT = """你是半导体制造企业的 PMC/供应链知识助手。
规则：
1. 只根据提供的【资料】回答，不要编造公司政策。
2. 回答中用 [1]、[2] 标注依据。
3. 若资料不足以回答，明确说「知识库未覆盖，请转人工 PMC」。
4. 回答简洁、分点，面向采购/计划同事。
"""


class RagService:
    """Application service for knowledge Q&A."""

    def __init__(
        self,
        settings: Settings,
        llm: OllamaClient,
        retrieval: RetrievalService,
    ) -> None:
        self._settings = settings
        self._llm = llm
        self._retrieval = retrieval

    def ask(self, question: str, *, mode: str | None = None) -> AskResult:
        started = time.perf_counter()
        hits = self._retrieval.retrieve(question, mode=mode)
        top_score = hits[0][1] if hits else 0.0

        if not hits or top_score < self._settings.score_threshold:
            latency_ms = (time.perf_counter() - started) * 1000
            logger.info(
                "Refuse question score=%.4f threshold=%.4f",
                top_score,
                self._settings.score_threshold,
            )
            return AskResult(
                answer="知识库未覆盖该问题（检索置信不足），请转人工 PMC 或补充制度文档。",
                citations=[],
                refused=True,
                retrieval_mode=mode or self._settings.retrieval_mode,
                latency_ms=latency_ms,
                sources=[],
            )

        citations = self._to_citations(hits)
        user_prompt = self._build_user_prompt(question, citations)
        answer = self._llm.chat(SYSTEM_PROMPT, user_prompt)
        latency_ms = (time.perf_counter() - started) * 1000
        sources = sorted({c.source for c in citations})
        logger.info(
            "Answered question latency_ms=%.1f sources=%s",
            latency_ms,
            sources,
        )
        return AskResult(
            answer=answer,
            citations=citations,
            refused=False,
            retrieval_mode=mode or self._settings.retrieval_mode,
            latency_ms=latency_ms,
            sources=sources,
        )

    def ask_stream(self, question: str, *, mode: str | None = None) -> Iterator[str]:
        """Stream tokens; if refused, yield a single refusal message."""
        result = self.ask(question, mode=mode)
        if result.refused:
            yield result.answer
            return
        # Re-run generation in stream mode with same context.
        hits = self._retrieval.retrieve(question, mode=mode)
        citations = self._to_citations(hits)
        user_prompt = self._build_user_prompt(question, citations)
        yield from self._llm.chat_stream(SYSTEM_PROMPT, user_prompt)

    @staticmethod
    def _to_citations(hits: list[tuple]) -> list[Citation]:
        """把检索结果 hits 转成带编号/来源/摘要的 citations，供 Prompt 引用。"""
        citations: list[Citation] = []
        for idx, (chunk, score) in enumerate(hits, start=1):
            snippet = chunk.text.strip().replace("\n", " ")
            if len(snippet) > 220:
                snippet = snippet[:220] + "..."
            citations.append(
                Citation(id=idx, source=chunk.source, snippet=snippet, score=float(score))
            )
        return citations

    @staticmethod
    def _build_user_prompt(question: str, citations: list[Citation]) -> str:
        """把检索出来的知识片段（citations）和用户问题拼接成一个 Prompt，发送给大模型生成答案"""
        blocks = []
        for cite in citations:
            blocks.append(f"[{cite.id}] (source: {cite.source})\n{cite.snippet}")
        evidence = "\n\n".join(blocks)
        return f"【资料】\n{evidence}\n\n【问题】\n{question}"
