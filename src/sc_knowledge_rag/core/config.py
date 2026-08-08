"""Application settings loaded from environment / .env."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Runtime configuration for the RAG service."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    ollama_base: str = Field(default="http://127.0.0.1:11434", alias="OLLAMA_BASE")
    chat_model: str = Field(default="qwen2.5:7b", alias="CHAT_MODEL")
    embed_model: str = Field(default="nomic-embed-text", alias="EMBED_MODEL")

    chroma_dir: Path = Field(default=PROJECT_ROOT / "data" / "chroma", alias="CHROMA_DIR")
    collection_name: str = Field(default="sc_knowledge", alias="COLLECTION_NAME")
    raw_data_dir: Path = Field(default=PROJECT_ROOT / "data" / "raw", alias="RAW_DATA_DIR")
    feedback_db: Path = Field(default=PROJECT_ROOT / "data" / "feedback.db", alias="FEEDBACK_DB")

    chunk_size: int = Field(default=600, alias="CHUNK_SIZE")
    chunk_overlap: int = Field(default=100, alias="CHUNK_OVERLAP")
    top_k: int = Field(default=5, alias="TOP_K")
    score_threshold: float = Field(default=0.25, alias="SCORE_THRESHOLD")
    retrieval_mode: str = Field(default="hybrid", alias="RETRIEVAL_MODE")  # hybrid | vector

    request_timeout_s: float = Field(default=120.0, alias="REQUEST_TIMEOUT_S")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")


@lru_cache
def get_settings() -> Settings:
    """Return cached settings singleton."""
    return Settings()
