"""Unit tests that do not require Ollama."""

from sc_knowledge_rag.domain.models import DocumentChunk
from sc_knowledge_rag.services.chunking import build_chunks, split_text
from sc_knowledge_rag.services.retrieval_service import reciprocal_rank_fusion


def test_split_text_respects_size() -> None:
    text = "第一段内容。\n\n" + ("很长的第二段" * 80)
    parts = split_text(text, chunk_size=100, chunk_overlap=20)
    assert parts
    assert all(len(p) <= 120 for p in parts)


def test_build_chunks_ids_stable() -> None:
    chunks = build_chunks(
        source="sop_demo.md",
        text="标题\n\n内容A\n\n内容B",
        chunk_size=50,
        chunk_overlap=10,
    )
    assert chunks[0].chunk_id.startswith("sop_demo.md::")
    assert chunks[0].source == "sop_demo.md"


def test_rrf_prefers_consensus() -> None:
    a = DocumentChunk(chunk_id="a", text="a", source="s1")
    b = DocumentChunk(chunk_id="b", text="b", source="s2")
    c = DocumentChunk(chunk_id="c", text="c", source="s3")
    ranking1 = [(a, 1.0), (b, 0.5)]
    ranking2 = [(b, 1.0), (c, 0.5)]
    fused = reciprocal_rank_fusion([ranking1, ranking2])
    assert fused[0][0].chunk_id == "b"
