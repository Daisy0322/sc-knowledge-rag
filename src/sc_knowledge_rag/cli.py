"""CLI 入口。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from sc_knowledge_rag.container import get_container
from sc_knowledge_rag.core.logging import setup_logging


def ingest_main() -> None:
    parser = argparse.ArgumentParser(description="将原始文档入库到 Chroma")
    parser.add_argument("--no-reset", action="store_true", help="不删除已有 collection")
    args = parser.parse_args()

    container = get_container()
    setup_logging(container.settings.log_level)
    stats = container.ingest.run(reset=not args.no_reset)
    # 入库后刷新 BM25
    container.retrieval._refresh_bm25()  # noqa: SLF001 - CLI 便捷调用
    print(json.dumps({"status": "ok", **stats}, ensure_ascii=False))


def eval_main() -> None:
    from sc_knowledge_rag.eval.runner import run_eval

    parser = argparse.ArgumentParser(
        description="跑金标评测并写出带版本号的 results/reports"
    )
    parser.add_argument(
        "--label",
        default="",
        help="面试迭代用的版本标签，如 v0.1-baseline / v0.2-hybrid",
    )
    parser.add_argument(
        "--note",
        default="",
        help="本轮改动说明（写入报告）",
    )
    parser.add_argument(
        "--gold",
        default="",
        help="可选：gold_set.json 路径（默认 ./eval/gold_set.json）",
    )
    args = parser.parse_args()

    container = get_container()
    setup_logging(container.settings.log_level)
    gold_path = Path(args.gold) if args.gold else None
    payload = run_eval(
        container,
        gold_path,
        label=args.label or None,
        note=args.note or None,
    )
    print(
        json.dumps(
            {
                "status": "ok",
                "stem": payload["stem"],
                "metrics": payload["metrics"],
                "result_path": payload["result_path"],
                "report_path": payload["report_path"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
