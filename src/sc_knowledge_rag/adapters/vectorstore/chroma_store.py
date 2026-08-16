"""Chroma 向量库适配器。"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import chromadb
from chromadb.api.models.Collection import Collection

from sc_knowledge_rag.core.logging import get_logger
from sc_knowledge_rag.domain.models import DocumentChunk

logger = get_logger(__name__)


class ChromaVectorStore:
    """持久化 Chroma collection 封装。"""

    def __init__(self, persist_dir: Path, collection_name: str) -> None:
        self._persist_dir = persist_dir
        self._collection_name = collection_name
        self._persist_dir.mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(path=str(self._persist_dir))
        self._collection: Collection = self._client.get_or_create_collection(
            name=self._collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    @property
    def count(self) -> int:
        return int(self._collection.count())

    def reset(self) -> None:
        """删除并重建 collection。"""
        try:
            self._client.delete_collection(self._collection_name)
        except Exception:  # noqa: BLE001 - chroma 不同版本异常类型不一
            logger.warning("Collection delete skipped / not found: %s", self._collection_name)
        self._collection = self._client.get_or_create_collection(
            name=self._collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def upsert_chunks(self, chunks: list[DocumentChunk], embeddings: list[list[float]]) -> None:
        if len(chunks) != len(embeddings):
            raise ValueError("chunks and embeddings length mismatch")
        if not chunks:
            return

        self._collection.upsert(
            ids=[c.chunk_id for c in chunks],
            documents=[c.text for c in chunks],
            embeddings=embeddings,
            metadatas=[
                {
                    "source": c.source,
                    "section": c.section,
                    **{k: str(v) for k, v in c.metadata.items()},
                }
                for c in chunks
            ],
        )
        logger.info("Upserted %s chunks into Chroma", len(chunks))

    def query(
        self,
        query_embedding: list[float],
        top_k: int,
    ) -> list[tuple[DocumentChunk, float]]:
        """返回文档块，并将余弦距离映射为类似相似度的分数。"""
        if self.count == 0:
            return []

        result = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k, self.count),
            include=["documents", "metadatas", "distances"],
        )
        docs = (result.get("documents") or [[]])[0]
        metas = (result.get("metadatas") or [[]])[0]
        distances = (result.get("distances") or [[]])[0]
        ids = (result.get("ids") or [[]])[0]

        scored: list[tuple[DocumentChunk, float]] = []
        for doc_id, text, meta, dist in zip(ids, docs, metas, distances, strict=False):
            meta = meta or {}
            # Chroma 余弦距离：越小越好。映射到 (0,1] 的相似度风格分数。
            score = 1.0 / (1.0 + float(dist))
            chunk = DocumentChunk(
                chunk_id=str(doc_id),
                text=str(text),
                source=str(meta.get("source", "unknown")),
                section=str(meta.get("section", "")),
                metadata={k: v for k, v in meta.items() if k not in {"source", "section"}},
            )
            scored.append((chunk, score))
        return scored

    def all_chunks(self) -> list[DocumentChunk]:
        """加载全部文档，供 BM25 建索引。"""
        if self.count == 0:
            return []
        raw: dict[str, Any] = self._collection.get(include=["documents", "metadatas"])
        ids = raw.get("ids") or []
        docs = raw.get("documents") or []
        metas = raw.get("metadatas") or []
        chunks: list[DocumentChunk] = []
        for doc_id, text, meta in zip(ids, docs, metas, strict=False):
            meta = meta or {}
            chunks.append(
                DocumentChunk(
                    chunk_id=str(doc_id),
                    text=str(text or ""),
                    source=str(meta.get("source", "unknown")),
                    section=str(meta.get("section", "")),
                )
            )
        return chunks
