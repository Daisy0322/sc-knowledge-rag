"""Load Markdown / PDF / Excel documents from disk."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from pypdf import PdfReader

from sc_knowledge_rag.core.exceptions import DocumentLoadError
from sc_knowledge_rag.core.logging import get_logger

logger = get_logger(__name__)

SUPPORTED_SUFFIXES = {".md", ".txt", ".pdf", ".xlsx", ".xls", ".csv"}


def load_documents(raw_dir: Path) -> list[tuple[str, str]]:
    """Return list of (source_name, text) from a directory."""
    if not raw_dir.exists():
        raise DocumentLoadError(f"Raw data directory not found: {raw_dir}")

    documents: list[tuple[str, str]] = []
    for path in sorted(raw_dir.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in SUPPORTED_SUFFIXES:
            continue
        try:
            text = _load_one(path)
        except Exception as exc:  # noqa: BLE001
            raise DocumentLoadError(f"Failed to load {path.name}: {exc}") from exc
        if text.strip():
            documents.append((path.name, text))
            logger.info("Loaded %s (%s chars)", path.name, len(text))
    return documents


def _load_one(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in {".md", ".txt"}:
        return path.read_text(encoding="utf-8")
    if suffix == ".pdf":
        reader = PdfReader(str(path))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n\n".join(pages)
    if suffix in {".xlsx", ".xls", ".csv"}:
        frame = pd.read_csv(path) if suffix == ".csv" else pd.read_excel(path)
        # Serialize tabular policy data into searchable text rows.
        lines = [f"表格文件: {path.name}", f"列: {', '.join(map(str, frame.columns))}"]
        for _, row in frame.iterrows():
            parts = [f"{col}={row[col]}" for col in frame.columns]
            lines.append(" | ".join(parts))
        return "\n".join(lines)
    raise DocumentLoadError(f"Unsupported file type: {path.suffix}")
