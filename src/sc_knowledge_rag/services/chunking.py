"""Text chunking utilities."""

from __future__ import annotations

from sc_knowledge_rag.domain.models import DocumentChunk


def split_text(text: str, chunk_size: int, chunk_overlap: int) -> list[str]:
    """Split text by paragraphs first, then by sliding window."""
    text = text.replace("\r\n", "\n").strip()
    if not text:
        return []

    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    units: list[str] = []
    for para in paragraphs:
        if len(para) <= chunk_size:
            units.append(para)
            continue
        start = 0
        while start < len(para):
            end = min(start + chunk_size, len(para))
            units.append(para[start:end])
            if end == len(para):
                break
            start = max(0, end - chunk_overlap)

    # Merge tiny leftovers into previous when possible
    merged: list[str] = []
    for unit in units:
        if merged and len(merged[-1]) + len(unit) + 1 <= chunk_size:
            merged[-1] = f"{merged[-1]}\n{unit}"
        else:
            merged.append(unit)
    return merged


def build_chunks(
    *,
    source: str,
    text: str,
    chunk_size: int,
    chunk_overlap: int,
    section: str = "",
) -> list[DocumentChunk]:
    """Create DocumentChunk list for one source document."""
    pieces = split_text(text, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    chunks: list[DocumentChunk] = []
    for idx, piece in enumerate(pieces):
        chunks.append(
            DocumentChunk(
                chunk_id=f"{source}::{idx}",
                text=piece,
                source=source,
                section=section or f"part-{idx}",
            )
        )
    return chunks
