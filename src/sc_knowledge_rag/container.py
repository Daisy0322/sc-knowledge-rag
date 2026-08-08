"""Composition root / dependency wiring."""

from __future__ import annotations

from functools import lru_cache

from sc_knowledge_rag.adapters.llm.ollama_client import OllamaClient
from sc_knowledge_rag.adapters.storage.feedback_repo import FeedbackRepository
from sc_knowledge_rag.adapters.vectorstore.chroma_store import ChromaVectorStore
from sc_knowledge_rag.core.config import Settings, get_settings
from sc_knowledge_rag.services.ingest_service import IngestService
from sc_knowledge_rag.services.rag_service import RagService
from sc_knowledge_rag.services.retrieval_service import RetrievalService


class Container:
    """Simple DI container for API and CLI."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.llm = OllamaClient(
            base_url=settings.ollama_base,
            chat_model=settings.chat_model,
            embed_model=settings.embed_model,
            timeout_s=settings.request_timeout_s,
        )
        self.store = ChromaVectorStore(settings.chroma_dir, settings.collection_name)
        self.retrieval = RetrievalService(settings, self.llm, self.store)
        self.rag = RagService(settings, self.llm, self.retrieval)
        self.ingest = IngestService(settings, self.llm, self.store)
        self.feedback = FeedbackRepository(settings.feedback_db)


@lru_cache
def get_container() -> Container:
    return Container(get_settings())
