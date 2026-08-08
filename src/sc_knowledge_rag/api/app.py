"""FastAPI application factory."""

from fastapi import FastAPI

from sc_knowledge_rag.api.routes import ask, feedback, health
from sc_knowledge_rag.core.config import get_settings
from sc_knowledge_rag.core.logging import setup_logging


def create_app() -> FastAPI:
    settings = get_settings()
    setup_logging(settings.log_level)

    app = FastAPI(
        title="SC Knowledge RAG",
        description="Supply-chain PMC knowledge RAG with hybrid retrieval and citations",
        version="0.1.0",
    )
    app.include_router(health.router)
    app.include_router(ask.router)
    app.include_router(feedback.router)
    return app


app = create_app()
