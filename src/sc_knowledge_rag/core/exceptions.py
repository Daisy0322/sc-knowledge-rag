"""领域与基础设施异常。"""


class ScKnowledgeRagError(Exception):
    """本服务的基础异常。"""


class OllamaUnavailableError(ScKnowledgeRagError):
    """无法连接 Ollama 时抛出。"""


class IndexNotReadyError(ScKnowledgeRagError):
    """向量 / 稀疏索引尚未就绪时抛出。"""


class DocumentLoadError(ScKnowledgeRagError):
    """源文档无法解析时抛出。"""
