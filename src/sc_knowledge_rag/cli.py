"""CLI entrypoints."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from sc_knowledge_rag.container import get_container
from sc_knowledge_rag.core.logging import setup_logging


def ingest_main() -> None:
    parser = argparse.ArgumentParser(description="Ingest raw documents into Chroma")
    parser.add_argument("--no-reset", action="store_true", help="Do not drop existing collection")
    args = parser.parse_args()

    container = get_container()
    setup_logging(container.settings.log_level)
    stats = container.ingest.run(reset=not args.no_reset)
    # Refresh BM25 after ingest
    container.retrieval._refresh_bm25()  # noqa: SLF001 - CLI convenience
    print(json.dumps({"status": "ok", **stats}, ensure_ascii=False))


def eval_main() -> None:
    from sc_knowledge_rag.eval.runner import run_eval

    container = get_container()
    setup_logging(container.settings.log_level)
    gold_path = Path(__file__).resolve().parents[2] / "eval" / "gold_set.json"
    # gold lives at repo root eval/
    gold_path = Path.cwd() / "eval" / "gold_set.json"
    report = run_eval(container, gold_path)
    out = Path.cwd() / "eval" / "results.md"
    out.write_text(report, encoding="utf-8")
    print(f"Wrote {out}")
