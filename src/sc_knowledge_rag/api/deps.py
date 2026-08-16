"""FastAPI 依赖注入提供者。"""

from sc_knowledge_rag.container import Container, get_container


def container_dep() -> Container:
    return get_container()
