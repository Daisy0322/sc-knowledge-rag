"""混合检索：稠密（Chroma）+ 稀疏（BM25），经 RRF 融合。"""

from __future__ import annotations

from sc_knowledge_rag.adapters.llm.ollama_client import OllamaClient
from sc_knowledge_rag.adapters.sparse.bm25_index import Bm25Index
from sc_knowledge_rag.adapters.vectorstore.chroma_store import ChromaVectorStore
from sc_knowledge_rag.core.config import Settings
from sc_knowledge_rag.core.exceptions import IndexNotReadyError
from sc_knowledge_rag.core.logging import get_logger
from sc_knowledge_rag.domain.models import DocumentChunk

logger = get_logger(__name__)


def reciprocal_rank_fusion(
    rankings: list[list[tuple[DocumentChunk, float]]],
    *,
    k: int = 60,
) -> list[tuple[DocumentChunk, float]]:
    """用倒数排名融合多路排序（返回分是 RRF，不是余弦相似度）。"""
    scores: dict[str, float] = {}
    payloads: dict[str, DocumentChunk] = {}
    for ranking in rankings:
        for rank, (chunk, _) in enumerate(ranking, start=1):
            scores[chunk.chunk_id] = scores.get(chunk.chunk_id, 0.0) + 1.0 / (k + rank)
            payloads[chunk.chunk_id] = chunk
    fused = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    return [(payloads[chunk_id], score) for chunk_id, score in fused]


class RetrievalService:
    """按用户查询检索 Top 文档块。"""

    def __init__(
        self,
        settings: Settings,
        llm: OllamaClient,
        store: ChromaVectorStore,
    ) -> None:
        self._settings = settings
        self._llm = llm
        self._store = store
        self._bm25: Bm25Index | None = None
        self._refresh_bm25()

    def _refresh_bm25(self) -> None:
        chunks = self._store.all_chunks()
        self._bm25 = Bm25Index(chunks)
        logger.info("BM25 index ready with %s chunks", len(chunks))

    def retrieve(
        self,
        query: str,
        *,
        top_k: int | None = None,
        mode: str | None = None,
    ) -> list[tuple[DocumentChunk, float]]:
        """返回 (chunk, 稠密相似度) 列表。

        排序规则：
          - vector 模式：按稠密相似度排序
          - hybrid 模式：按 RRF 排序（向量 + BM25），但对外挂的 score
            仍是稠密相似度（仅来自 BM25 的块记为 0.0）

        为什么不直接把原始 RRF 当分？
          RRF 数值约 0.01–0.03，不能与按余弦相似度标定的 SCORE_THRESHOLD（约 0–1）比较。
        """
        if self._store.count == 0:
            raise IndexNotReadyError("Vector index is empty. Run ingest first.")

        top_k = top_k or self._settings.top_k
        mode = (mode or self._settings.retrieval_mode).lower()
        candidate_k = max(top_k * 4, 20)

        query_embedding = self._llm.embed(query)
        dense = self._store.query(query_embedding, top_k=candidate_k)
        dense_score = {chunk.chunk_id: score for chunk, score in dense}

        if mode == "vector":
            return dense[:top_k]

        if self._bm25 is None:
            self._refresh_bm25()
        assert self._bm25 is not None
        sparse = self._bm25.search(query, top_k=candidate_k)
        fused = reciprocal_rank_fusion([dense, sparse])[:top_k]
        # 保留混合排序；对外暴露稠密相似度，供拒答门控与日志使用
        return [(chunk, float(dense_score.get(chunk.chunk_id, 0.0))) for chunk, _rrf in fused]
