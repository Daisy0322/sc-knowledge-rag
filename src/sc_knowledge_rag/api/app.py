"""FastAPI 应用工厂。"""

from fastapi import FastAPI

from sc_knowledge_rag.api.routes import ask, feedback, health
from sc_knowledge_rag.core.config import get_settings
from sc_knowledge_rag.core.logging import setup_logging


def create_app() -> FastAPI:
    settings = get_settings()
    setup_logging(settings.log_level)

    app = FastAPI(
        title="SC Knowledge RAG",
        description="供应链 PMC 知识库 RAG：混合检索 + 引用溯源",
        version="0.1.0",
    )
    app.include_router(health.router)
    app.include_router(ask.router)
    app.include_router(feedback.router)
    return app


app = create_app()
