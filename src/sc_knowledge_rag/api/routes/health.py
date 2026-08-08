"""Health route."""

from fastapi import APIRouter, Depends

from sc_knowledge_rag.api.deps import container_dep
from sc_knowledge_rag.api.schemas import HealthResponse
from sc_knowledge_rag.container import Container

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health(container: Container = Depends(container_dep)) -> HealthResponse:
    return HealthResponse(
        status="ok",
        ollama=container.llm.healthcheck(),
        indexed_chunks=container.store.count,
    )
