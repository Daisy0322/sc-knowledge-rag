"""RAG 编排：检索 → 增强 → 生成 / 拒答。"""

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

# Prompt 约定的拒答标记。评测/UI 看的是 AskResult.refused，不是回答原文。
REFUSE_PHRASE = "知识库未覆盖"
REFUSE_ANSWER = "知识库未覆盖，请转人工 PMC。"


def _is_verbal_refuse(answer: str) -> bool:
    """模型按 Prompt 写出拒答标记时，视为代码层 refused。"""
    return REFUSE_PHRASE in (answer or "")


class RagService:
    """知识问答应用服务。"""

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
        # Hybrid retrieval returns RRF scores.
        gate_score = max((score for _, score in hits), default=0.0)

        if not hits:
            latency_ms = (time.perf_counter() - started) * 1000
            logger.info(
                "Refuse question (empty hits) gate_score=%.4f",
                gate_score,
            )
            return AskResult(
                answer=REFUSE_ANSWER,
                citations=[],
                refused=True,
                retrieval_mode=mode or self._settings.retrieval_mode,
                latency_ms=latency_ms,
                sources=[],
                gate_score=gate_score,
            )

        citations = self._to_citations(hits)
        user_prompt = self._build_user_prompt(question, citations)
        answer = self._llm.chat(SYSTEM_PROMPT, user_prompt)
        # hybrid 几乎总会有 hits，dense gate_score 又与「该不该答」重叠（本轮 0.68–0.87），
        # 不能再用 SCORE_THRESHOLD=0.25。改认 Prompt 约定的口头拒答。
        refused = _is_verbal_refuse(answer)
        if refused:
            answer = REFUSE_ANSWER
            citations = []
            sources: list[str] = []
        else:
            sources = sorted({c.source for c in citations})
        latency_ms = (time.perf_counter() - started) * 1000
        logger.info(
            "Answered question latency_ms=%.1f gate_score=%.4f refused=%s sources=%s",
            latency_ms,
            gate_score,
            refused,
            sources,
        )
        return AskResult(
            answer=answer,
            citations=citations,
            refused=refused,
            retrieval_mode=mode or self._settings.retrieval_mode,
            latency_ms=latency_ms,
            sources=sources,
            gate_score=gate_score,
        )

    def ask_stream(self, question: str, *, mode: str | None = None) -> Iterator[str]:
        """流式输出 token；若拒答则只 yield 一条拒答文案。"""
        result = self.ask(question, mode=mode)
        if result.refused:
            yield result.answer
            return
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
        """拼接资料与问题，供生成。"""
        blocks = []
        for cite in citations:
            blocks.append(f"[{cite.id}] (source: {cite.source})\n{cite.snippet}")
        evidence = "\n\n".join(blocks)
        return f"【资料】\n{evidence}\n\n【问题】\n{question}"
