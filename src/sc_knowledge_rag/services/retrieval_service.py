"""Hybrid retrieval: dense (Chroma) + sparse (BM25) with RRF fusion."""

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
    """Fuse multiple ranked lists by reciprocal rank."""
    scores: dict[str, float] = {}
    payloads: dict[str, DocumentChunk] = {}
    for ranking in rankings:
        for rank, (chunk, _) in enumerate(ranking, start=1):
            scores[chunk.chunk_id] = scores.get(chunk.chunk_id, 0.0) + 1.0 / (k + rank)
            payloads[chunk.chunk_id] = chunk
    fused = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    return [(payloads[chunk_id], score) for chunk_id, score in fused]


class RetrievalService:
    """Retrieve top chunks for a user query."""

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
        if self._store.count == 0:
            raise IndexNotReadyError("Vector index is empty. Run ingest first.")

        top_k = top_k or self._settings.top_k
        mode = (mode or self._settings.retrieval_mode).lower()
        candidate_k = max(top_k * 4, 20)

        query_embedding = self._llm.embed(query)
        dense = self._store.query(query_embedding, top_k=candidate_k)

        if mode == "vector":
            return dense[:top_k]

        if self._bm25 is None:
            self._refresh_bm25()
        assert self._bm25 is not None
        sparse = self._bm25.search(query, top_k=candidate_k)
        fused = reciprocal_rank_fusion([dense, sparse])
        return fused[:top_k]
