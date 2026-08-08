"""Domain and infrastructure exceptions."""


class ScKnowledgeRagError(Exception):
    """Base error for this service."""


class OllamaUnavailableError(ScKnowledgeRagError):
    """Raised when Ollama cannot be reached."""


class IndexNotReadyError(ScKnowledgeRagError):
    """Raised when vector / sparse indexes are missing."""


class DocumentLoadError(ScKnowledgeRagError):
    """Raised when a source document cannot be parsed."""
