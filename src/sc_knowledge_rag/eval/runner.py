"""Offline / online evaluation runner."""

from __future__ import annotations

import json
from pathlib import Path

from sc_knowledge_rag.container import Container
from sc_knowledge_rag.core.logging import get_logger

logger = get_logger(__name__)


def run_eval(container: Container, gold_path: Path) -> str:
    """Compute Recall@k style metrics against a gold JSON set."""
    cases = json.loads(gold_path.read_text(encoding="utf-8"))
    top_k = container.settings.top_k
    hit = 0
    cite_hit = 0
    refuse_ok = 0
    unanswerable = 0
    lines = [
        "# Eval Results",
        "",
        f"- cases: {len(cases)}",
        f"- top_k: {top_k}",
        f"- mode: {container.settings.retrieval_mode}",
        "",
        "## Failures",
        "",
    ]

    for case in cases:
        question = case["question"]
        gold_sources = set(case.get("gold_sources") or [])
        expect_refuse = bool(case.get("unanswerable", False))
        if expect_refuse:
            unanswerable += 1

        result = container.rag.ask(question)
        retrieved_sources = {c.source for c in result.citations}

        if expect_refuse:
            if result.refused:
                refuse_ok += 1
            else:
                lines.append(f"- UNANSWERABLE missed: {question}")
            continue

        if gold_sources & retrieved_sources:
            hit += 1
            cite_hit += 1
        else:
            # still count retrieval-only via retrieve API
            try:
                ranked = container.retrieval.retrieve(question)
                ranked_sources = {c.source for c, _ in ranked}
                if gold_sources & ranked_sources:
                    hit += 1
                else:
                    lines.append(
                        f"- MISS: {question} | got={sorted(ranked_sources)} "
                        f"| gold={sorted(gold_sources)}"
                    )
            except Exception as exc:  # noqa: BLE001
                lines.append(f"- ERROR: {question} | {exc}")

            if gold_sources & retrieved_sources:
                cite_hit += 1

    answerable = max(len(cases) - unanswerable, 1)
    recall = hit / answerable
    citation = cite_hit / answerable
    refuse_rate = (refuse_ok / unanswerable) if unanswerable else 1.0

    summary = [
        "# Eval Results",
        "",
        f"- cases: {len(cases)}",
        f"- answerable: {answerable}",
        f"- recall@{top_k}: {recall:.3f}",
        f"- citation_hit: {citation:.3f}",
        f"- unanswerable_correct: {refuse_ok}/{unanswerable} ({refuse_rate:.3f})",
        "",
        "## Failures",
        "",
    ]
    # Keep failure lines from first pass (skip header duplicates)
    failure_body = [ln for ln in lines if ln.startswith("- ")]
    if not failure_body:
        failure_body = ["- none"]
    report = "\n".join(summary + failure_body) + "\n"
    logger.info(
        "Eval done recall=%.3f citation=%.3f refuse=%.3f",
        recall,
        citation,
        refuse_rate,
    )
    return report
