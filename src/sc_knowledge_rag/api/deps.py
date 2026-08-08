"""FastAPI dependency providers."""

from sc_knowledge_rag.container import Container, get_container


def container_dep() -> Container:
    return get_container()
