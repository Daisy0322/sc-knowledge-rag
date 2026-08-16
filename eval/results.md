# Latest eval

See `reports/run_20260815_003155_v0-1c-verbal-refuse.md` and `results/run_20260815_003155_v0-1c-verbal-refuse.json`.

# Eval Report · run_20260815_003155_v0-1c-verbal-refuse

- label: `v0.1c-verbal-refuse`
- note: map 知识库未覆盖 to refused=true
- started: 2026-08-15T00:31:55+08:00
- finished: 2026-08-15T00:48:57+08:00

## Config

- retrieval_mode: `hybrid`
- top_k: `5`
- chunk_size/overlap: `600` / `100`
- score_threshold: `0.25`
- models: chat=`qwen2.5:7b` embed=`nomic-embed-text`

## Metrics

- cases: 50 (answerable=44, unanswerable=6)
- recall@5: **0.818**  _(gold in retrieve Top-k)_
- answered_rate: **0.841**  _(ask() did not refuse; answerable_refused=1)_
- citation_hit: **0.946**  _(gold in citations; denom=answered only=37)_
- unanswerable_correct: **6/6** (1.000)

## Diagnosis

ok

## Failures

- MISS [Q003]: 补货触发后采购要做什么？ | got=['lead_time_tiers.xlsx', 'sop_alternate_part.md', 'sop_ecn_po.md', 'sop_excess_obsolete.md', 'sop_iqc.md'] | gold=['sop_safety_stock.md']
- ANSWERABLE_REFUSED [Q004]: 战略备料是否走默认安全库存SOP阈值？ | gate_score=0.8460623558637589 threshold=0.25 | retrieved=['sop_alternate_part.md', 'sop_iqc.md', 'sop_leadtime_change.md', 'sop_safety_stock.md', 'sop_supplier_onboarding.md']
- MISS [Q005]: 急单金额超过20万需要谁审批？ | got=['lead_time_tiers.xlsx', 'sop_alternate_part.md', 'sop_eol_ltb.md', 'sop_excess_obsolete.md', 'sop_leadtime_buffer.md'] | gold=['sop_urgent_po.md']
- MISS [Q006]: 什么情况下可以申请急单？ | got=['lead_time_tiers.xlsx', 'sop_alternate_part.md', 'sop_excess_obsolete.md', 'sop_iqc.md', 'sop_leadtime_change.md'] | gold=['sop_urgent_po.md']
- MISS [Q009]: 未经审批能否口头让供应商先发货后补单？ | got=['sop_alternate_part.md', 'sop_ecn_po.md', 'sop_eol_ltb.md', 'sop_excess_obsolete.md', 'sop_iqc.md'] | gold=['sop_urgent_po.md']
- MISS [Q028]: 供应商准入流程顺序是什么？ | got=['lead_time_tiers.xlsx', 'sop_alternate_part.md', 'sop_ecn_po.md', 'sop_excess_obsolete.md', 'sop_iqc.md'] | gold=['sop_supplier_onboarding.md']
- MISS [Q029]: 寄售仓物料所有权归谁？ | got=['lead_time_tiers.xlsx', 'sop_alternate_part.md', 'sop_excess_obsolete.md', 'sop_iqc.md', 'sop_safety_stock.md'] | gold=['sop_vmi.md']
- MISS [Q031]: 寄售盘亏超过多少需要联合调查？ | got=['lead_time_tiers.xlsx', 'sop_alternate_part.md', 'sop_ecn_po.md', 'sop_excess_obsolete.md', 'sop_iqc.md'] | gold=['sop_vmi.md']
- MISS [Q044]: OTIF属于供应商评审的哪类指标？ | got=['sop_alternate_part.md', 'sop_excess_obsolete.md', 'sop_iqc.md', 'sop_leadtime_change.md', 'sop_moq_exception.md'] | gold=['sop_supplier_onboarding.md', 'supplier_score_policy.pdf']

## Interview tip

先分清 recall / answered_rate / citation_hit；不要把 answerable_refused 误读成 citation 匹配失败。
