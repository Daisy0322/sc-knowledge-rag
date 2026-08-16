"""评测指标解耦的单元测试（不依赖 Ollama）。"""

from sc_knowledge_rag.domain.models import AskResult, Citation
from sc_knowledge_rag.eval.runner import evaluate_answerable_case
from sc_knowledge_rag.services.rag_service import _is_verbal_refuse


def test_refused_with_retrieval_hit_is_not_cite_miss() -> None:
    result = AskResult(answer="拒答", citations=[], refused=True, gate_score=0.02)
    scored = evaluate_answerable_case(
        gold_sources={"sop_safety_stock.md"},
        retrieved_sources={"sop_safety_stock.md", "sop_iqc.md"},
        result=result,
    )
    assert scored["retrieval_hit"] is True
    assert scored["answered"] is False
    assert scored["citation_hit"] is False
    assert scored["status"] == "answerable_refused"


def test_answered_citation_hit() -> None:
    result = AskResult(
        answer="根据制度...",
        citations=[
            Citation(id=1, source="sop_safety_stock.md", snippet="PMC触发", score=0.7)
        ],
        refused=False,
        gate_score=0.7,
    )
    scored = evaluate_answerable_case(
        gold_sources={"sop_safety_stock.md"},
        retrieved_sources={"sop_safety_stock.md"},
        result=result,
    )
    assert scored["status"] == "ok"
    assert scored["citation_hit"] is True


def test_answered_but_wrong_citations() -> None:
    result = AskResult(
        answer="...",
        citations=[Citation(id=1, source="sop_iqc.md", snippet="IQC", score=0.6)],
        refused=False,
        gate_score=0.6,
    )
    scored = evaluate_answerable_case(
        gold_sources={"sop_safety_stock.md"},
        retrieved_sources={"sop_safety_stock.md", "sop_iqc.md"},
        result=result,
    )
    assert scored["retrieval_hit"] is True
    assert scored["status"] == "cite_miss"


def test_verbal_refuse_detects_prompt_phrase() -> None:
    assert _is_verbal_refuse("知识库未覆盖，请转人工 PMC。[1][2]")
    assert _is_verbal_refuse("知识库未覆盖，请转人工 PMC。\n\n红灯高挂映新春")
    assert not _is_verbal_refuse("急单金额不到5万元由PMC主管审批。[4]")
    assert not _is_verbal_refuse("")
