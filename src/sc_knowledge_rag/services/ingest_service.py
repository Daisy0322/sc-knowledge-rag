"""Ingest pipeline: load → chunk → embed → upsert."""

from __future__ import annotations

from sc_knowledge_rag.adapters.llm.ollama_client import OllamaClient
from sc_knowledge_rag.adapters.vectorstore.chroma_store import ChromaVectorStore
from sc_knowledge_rag.core.config import Settings
from sc_knowledge_rag.core.logging import get_logger
from sc_knowledge_rag.services.chunking import build_chunks
from sc_knowledge_rag.services.document_loader import load_documents

logger = get_logger(__name__)


class IngestService:
    """Rebuild the knowledge index from `data/raw`."""

    def __init__(
        self,
        settings: Settings,
        llm: OllamaClient,
        store: ChromaVectorStore,
    ) -> None:
        self._settings = settings
        self._llm = llm
        self._store = store

    def run(self, *, reset: bool = True) -> dict[str, int]:
        docs = load_documents(self._settings.raw_data_dir)
        if not docs:
            raise RuntimeError(f"No documents found in {self._settings.raw_data_dir}")

        if reset:
            self._store.reset()

        all_chunks = []
        for source, text in docs:
            all_chunks.extend(
                build_chunks(
                    source=source,
                    text=text,
                    chunk_size=self._settings.chunk_size,
                    chunk_overlap=self._settings.chunk_overlap,
                )
            )

        logger.info("Embedding %s chunks ...", len(all_chunks))
        embeddings = self._llm.embed_documents([c.text for c in all_chunks])
        self._store.upsert_chunks(all_chunks, embeddings)
        return {"documents": len(docs), "chunks": len(all_chunks)}
