"""离线/在线评测运行器，产出带版本号的结果与报告。"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from sc_knowledge_rag.container import Container
from sc_knowledge_rag.core.logging import get_logger
from sc_knowledge_rag.domain.models import AskResult

logger = get_logger(__name__)


def _repo_eval_dir() -> Path:
    """尽量返回仓库下的 `eval` 目录（不依赖当前工作目录）。"""
    cwd_eval = Path.cwd() / "eval"
    if (cwd_eval / "gold_set.json").exists():
        return cwd_eval
    return Path(__file__).resolve().parents[3] / "eval"


def evaluate_answerable_case(
    *,
    gold_sources: set[str],
    retrieved_sources: set[str],
    result: AskResult,
) -> dict[str, Any]:
    """对一道可答题打分解耦指标。

    定义（面试可直接口述）：
    - retrieval_hit：金标来源出现在 retrieve() 的 Top-k 中
    - answered：ask() 未拒答
    - citation_hit：仅在已回答时，金标是否出现在 result.citations
      （citations 即写入 Prompt 的证据片段）

    gold_sources 是标准答案要求的文档；retrieved_sources 是实际 Top-K 找到的文档。
    """
    retrieval_hit = bool(gold_sources & retrieved_sources)
    citation_sources = {c.source for c in result.citations}
    answered = not result.refused
    citation_hit = bool(answered and (gold_sources & citation_sources))

    if not retrieval_hit:
        status = "retrieval_miss"
    elif not answered:
        # 金标已检索到，但 ask() 拒答（多为分数门控）→ 不是引用链路问题
        status = "answerable_refused"
    elif citation_hit:
        status = "ok"
    else:
        status = "cite_miss"

    return {
        "retrieval_hit": retrieval_hit,
        "answered": answered,
        "citation_hit": citation_hit,
        "citation_sources": sorted(citation_sources),
        "status": status,
    }


def run_eval(
    container: Container,
    gold_path: Path | None = None,
    *,
    label: str | None = None,
    note: str | None = None,
) -> dict[str, Any]:
    """跑金标集评测，并持久化 JSON 结果与 Markdown 报告。"""
    eval_dir = _repo_eval_dir()
    gold_path = gold_path or (eval_dir / "gold_set.json")
    results_dir = eval_dir / "results"
    reports_dir = eval_dir / "reports"
    results_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    cases = json.loads(gold_path.read_text(encoding="utf-8"))
    top_k = container.settings.top_k
    mode = container.settings.retrieval_mode
    started = datetime.now().astimezone()
    run_id = started.strftime("%Y%m%d_%H%M%S")
    safe_label = _slug(label) if label else ""
    stem = f"run_{run_id}" + (f"_{safe_label}" if safe_label else "")

    retrieval_hits = 0
    citation_hits = 0
    answered_n = 0
    answerable_refused = 0
    refuse_ok = 0
    unanswerable = 0
    case_rows: list[dict[str, Any]] = []
    failures: list[str] = []

    for case in cases:
        case_id = case.get("id", "")
        question = case["question"]
        gold_sources = set(case.get("gold_sources") or [])
        expect_refuse = bool(case.get("unanswerable", False))
        category = case.get("category", "")

        if expect_refuse:
            unanswerable += 1

        result = container.rag.ask(question)

        if expect_refuse:
            if result.refused:
                refuse_ok += 1
                status = "refuse_ok"
            else:
                status = "refuse_miss"
                failures.append(f"- UNANSWERABLE missed [{case_id}]: {question}")
            case_rows.append(
                {
                    "id": case_id,
                    "category": category,
                    "question": question,
                    "unanswerable": True,
                    "gold_sources": [],
                    "retrieved_sources": [],
                    "citation_sources": [c.source for c in result.citations],
                    "refused": result.refused,
                    "retrieval_hit": None,
                    "answered": not result.refused,
                    "citation_hit": None,
                    "status": status,
                    "gate_score": result.gate_score,
                    "latency_ms": result.latency_ms,
                    "answer_preview": (result.answer or "")[:240],
                }
            )
            continue

        try:
            ranked = container.retrieval.retrieve(question)
            retrieved_sources = {c.source for c, _ in ranked}
        except Exception as exc:  # noqa: BLE001
            failures.append(f"- ERROR [{case_id}]: {question} | {exc}")
            case_rows.append(
                {
                    "id": case_id,
                    "category": category,
                    "question": question,
                    "unanswerable": False,
                    "status": "error",
                    "error": str(exc),
                }
            )
            continue

        scored = evaluate_answerable_case(
            gold_sources=gold_sources,
            retrieved_sources=retrieved_sources,
            result=result,
        )
        if scored["retrieval_hit"]:
            retrieval_hits += 1
        if scored["answered"]:
            answered_n += 1
        if scored["citation_hit"]:
            citation_hits += 1
        if scored["status"] == "answerable_refused":
            answerable_refused += 1
            failures.append(
                f"- ANSWERABLE_REFUSED [{case_id}]: {question} | "
                f"gate_score={result.gate_score} threshold={container.settings.score_threshold} | "
                f"retrieved={sorted(retrieved_sources)}"
            )
        elif scored["status"] == "retrieval_miss":
            failures.append(
                f"- MISS [{case_id}]: {question} | got={sorted(retrieved_sources)} "
                f"| gold={sorted(gold_sources)}"
            )
        elif scored["status"] == "cite_miss":
            failures.append(
                f"- CITE_MISS [{case_id}]: {question} | "
                f"citations={scored['citation_sources']} | gold={sorted(gold_sources)}"
            )

        case_rows.append(
            {
                "id": case_id,
                "category": category,
                "question": question,
                "unanswerable": False,
                "gold_sources": sorted(gold_sources),
                "retrieved_sources": sorted(retrieved_sources),
                "citation_sources": scored["citation_sources"],
                "refused": result.refused,
                "retrieval_hit": scored["retrieval_hit"],
                "answered": scored["answered"],
                "citation_hit": scored["citation_hit"],
                "status": scored["status"],
                "gate_score": result.gate_score,
                "latency_ms": result.latency_ms,
                "answer_preview": (result.answer or "")[:240],
            }
        )

    answerable = max(len(cases) - unanswerable, 1)
    recall = retrieval_hits / answerable
    # citation_hit 分母只用真正产出回答（未拒答）的题目
    citation = (citation_hits / answered_n) if answered_n else 0.0
    answered_rate = answered_n / answerable
    refuse_rate = (refuse_ok / unanswerable) if unanswerable else 1.0
    finished = datetime.now().astimezone()

    metrics = {
        "cases": len(cases),
        "answerable": answerable,
        "unanswerable": unanswerable,
        f"recall@{top_k}": round(recall, 4),
        "answered_rate": round(answered_rate, 4),
        "answerable_refused": answerable_refused,
        "citation_hit": round(citation, 4),
        "citation_hit_note": "denominator=answered (non-refused) answerable cases only",
        "unanswerable_correct": f"{refuse_ok}/{unanswerable}",
        "unanswerable_rate": round(refuse_rate, 4),
        "retrieval_hits": retrieval_hits,
        "citation_hits": citation_hits,
        "answered": answered_n,
        "refuse_ok": refuse_ok,
    }

    payload: dict[str, Any] = {
        "run_id": run_id,
        "stem": stem,
        "label": label or "",
        "note": note or "",
        "started_at": started.isoformat(timespec="seconds"),
        "finished_at": finished.isoformat(timespec="seconds"),
        "config": {
            "retrieval_mode": mode,
            "top_k": top_k,
            "chunk_size": container.settings.chunk_size,
            "chunk_overlap": container.settings.chunk_overlap,
            "score_threshold": container.settings.score_threshold,
            "chat_model": container.settings.chat_model,
            "embed_model": container.settings.embed_model,
        },
        "metrics": metrics,
        "cases": case_rows,
        "diagnosis": _diagnose(metrics, mode, container.settings.score_threshold),
    }

    result_path = results_dir / f"{stem}.json"
    report_path = reports_dir / f"{stem}.md"
    report_md = _render_report(payload, failures)

    result_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    report_path.write_text(report_md, encoding="utf-8")
    (results_dir / "latest.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (reports_dir / "latest.md").write_text(report_md, encoding="utf-8")
    (eval_dir / "results.md").write_text(
        f"# Latest eval\n\nSee `{report_path.relative_to(eval_dir).as_posix()}` "
        f"and `{result_path.relative_to(eval_dir).as_posix()}`.\n\n"
        + report_md,
        encoding="utf-8",
    )

    logger.info(
        "Eval done stem=%s recall=%.3f answered_rate=%.3f citation=%.3f refuse=%.3f",
        stem,
        recall,
        answered_rate,
        citation,
        refuse_rate,
    )
    payload["result_path"] = str(result_path)
    payload["report_path"] = str(report_path)
    return payload


def _diagnose(metrics: dict[str, Any], mode: str, threshold: float) -> str:
    if metrics.get("answered", 0) == 0 and metrics.get("answerable_refused", 0) > 0:
        return (
            "所有可答题都被 ask() 拒答，因此 citation_hit 按定义无意义/为 0。"
            f"当前 retrieval_mode={mode}，拒答比较的是 gate_score 与 "
            f"score_threshold={threshold}。若 mode=hybrid，请确认 gate_score 用的是稠密相似度"
            "（而不是原始 RRF≈0.01–0.03），否则门控会几乎总是触发。"
        )
    if metrics.get("citation_hit", 1) == 0 and metrics.get("answered", 0) > 0:
        return (
            "模型已回答，但金标来源从未出现在 citations 中——"
            "检查 citation 组装逻辑 / 源文件名是否一致。"
        )
    return "ok"


def _slug(text: str) -> str:
    parts: list[str] = []
    for ch in text.strip().replace(" ", "-"):
        parts.append(ch if (ch.isalnum() or ch in "-_") else "-")
    slug = "".join(parts).strip("-")
    while "--" in slug:
        slug = slug.replace("--", "-")
    return slug[:40] or "run"


def _render_report(payload: dict[str, Any], failures: list[str]) -> str:
    m = payload["metrics"]
    cfg = payload["config"]
    top_k = cfg["top_k"]
    lines = [
        f"# Eval Report · {payload['stem']}",
        "",
        f"- label: `{payload.get('label') or '-'}`",
        f"- note: {payload.get('note') or '-'}",
        f"- started: {payload['started_at']}",
        f"- finished: {payload['finished_at']}",
        "",
        "## Config",
        "",
        f"- retrieval_mode: `{cfg['retrieval_mode']}`",
        f"- top_k: `{top_k}`",
        f"- chunk_size/overlap: `{cfg['chunk_size']}` / `{cfg['chunk_overlap']}`",
        f"- score_threshold: `{cfg['score_threshold']}`",
        f"- models: chat=`{cfg['chat_model']}` embed=`{cfg['embed_model']}`",
        "",
        "## Metrics",
        "",
        f"- cases: {m['cases']} (answerable={m['answerable']}, unanswerable={m['unanswerable']})",
        f"- recall@{top_k}: **{m[f'recall@{top_k}']:.3f}**  _(gold in retrieve Top-k)_",
        f"- answered_rate: **{m['answered_rate']:.3f}**  "
        f"_(ask() did not refuse; answerable_refused={m['answerable_refused']})_",
        f"- citation_hit: **{m['citation_hit']:.3f}**  "
        f"_(gold in citations; denom=answered only={m['answered']})_",
        f"- unanswerable_correct: **{m['unanswerable_correct']}** ({m['unanswerable_rate']:.3f})",
        "",
        "## Diagnosis",
        "",
        payload.get("diagnosis") or "ok",
        "",
        "## Failures",
        "",
    ]
    if failures:
        lines.extend(failures)
    else:
        lines.append("- none")
    lines.extend(
        [
            "",
            "## Interview tip",
            "",
            "先分清 recall / answered_rate / citation_hit；"
            "不要把 answerable_refused 误读成 citation 匹配失败。",
            "",
        ]
    )
    return "\n".join(lines)
