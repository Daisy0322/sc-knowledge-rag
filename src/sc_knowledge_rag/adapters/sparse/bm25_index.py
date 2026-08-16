"""BM25 稀疏检索适配器。"""

from __future__ import annotations

import re

from rank_bm25 import BM25Okapi

from sc_knowledge_rag.domain.models import DocumentChunk

_TOKEN_RE = re.compile(r"[\w\u4e00-\u9fff]+", re.UNICODE)


def tokenize(text: str) -> list[str]:
    """面向中英混排 PMC 文本的轻量分词。"""
    return [t.lower() for t in _TOKEN_RE.findall(text)]


class Bm25Index:
    """基于文档块的内存 BM25 索引。"""

    def __init__(self, chunks: list[DocumentChunk]) -> None:
        self._chunks = chunks
        self._corpus_tokens = [tokenize(c.text) for c in chunks]
        self._bm25 = BM25Okapi(self._corpus_tokens) if chunks else None

    def search(self, query: str, top_k: int) -> list[tuple[DocumentChunk, float]]:
        if not self._bm25 or not self._chunks:
            return []
        scores = self._bm25.get_scores(tokenize(query))
        ranked = sorted(
            enumerate(scores),
            key=lambda item: item[1],
            reverse=True,
        )[:top_k]
        max_score = max((s for _, s in ranked), default=0.0) or 1.0
        return [(self._chunks[i], float(score) / float(max_score)) for i, score in ranked]
