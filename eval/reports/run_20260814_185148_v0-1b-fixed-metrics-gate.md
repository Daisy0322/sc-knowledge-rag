# Eval Report · run_20260814_185148_v0-1b-fixed-metrics-gate

- label: `v0.1b-fixed-metrics-gate`
- note: fix eval citation denom + remove RRF score gate for hybrid
- started: 2026-08-14T18:51:48+08:00
- finished: 2026-08-14T19:07:39+08:00

## Config

- retrieval_mode: `hybrid`
- top_k: `5`
- chunk_size/overlap: `600` / `100`
- score_threshold: `0.25`
- models: chat=`qwen2.5:7b` embed=`nomic-embed-text`

## Metrics

- cases: 50 (answerable=44, unanswerable=6)
- recall@5: **0.818**  _(gold in retrieve Top-k)_
- answered_rate: **1.000**  _(ask() did not refuse; answerable_refused=0)_
- citation_hit: **0.818**  _(gold in citations; denom=answered only=44)_
- unanswerable_correct: **0/6** (0.000)

## Diagnosis

ok

## Failures

- MISS [Q003]: 补货触发后采购要做什么？ | got=['lead_time_tiers.xlsx', 'sop_alternate_part.md', 'sop_ecn_po.md', 'sop_excess_obsolete.md', 'sop_iqc.md'] | gold=['sop_safety_stock.md']
- MISS [Q005]: 急单金额超过20万需要谁审批？ | got=['lead_time_tiers.xlsx', 'sop_alternate_part.md', 'sop_eol_ltb.md', 'sop_excess_obsolete.md', 'sop_leadtime_buffer.md'] | gold=['sop_urgent_po.md']
- MISS [Q006]: 什么情况下可以申请急单？ | got=['lead_time_tiers.xlsx', 'sop_alternate_part.md', 'sop_excess_obsolete.md', 'sop_iqc.md', 'sop_leadtime_change.md'] | gold=['sop_urgent_po.md']
- MISS [Q009]: 未经审批能否口头让供应商先发货后补单？ | got=['sop_alternate_part.md', 'sop_ecn_po.md', 'sop_eol_ltb.md', 'sop_excess_obsolete.md', 'sop_iqc.md'] | gold=['sop_urgent_po.md']
- MISS [Q028]: 供应商准入流程顺序是什么？ | got=['lead_time_tiers.xlsx', 'sop_alternate_part.md', 'sop_ecn_po.md', 'sop_excess_obsolete.md', 'sop_iqc.md'] | gold=['sop_supplier_onboarding.md']
- MISS [Q029]: 寄售仓物料所有权归谁？ | got=['lead_time_tiers.xlsx', 'sop_alternate_part.md', 'sop_excess_obsolete.md', 'sop_iqc.md', 'sop_safety_stock.md'] | gold=['sop_vmi.md']
- MISS [Q031]: 寄售盘亏超过多少需要联合调查？ | got=['lead_time_tiers.xlsx', 'sop_alternate_part.md', 'sop_ecn_po.md', 'sop_excess_obsolete.md', 'sop_iqc.md'] | gold=['sop_vmi.md']
- MISS [Q044]: OTIF属于供应商评审的哪类指标？ | got=['sop_alternate_part.md', 'sop_excess_obsolete.md', 'sop_iqc.md', 'sop_leadtime_change.md', 'sop_moq_exception.md'] | gold=['sop_supplier_onboarding.md', 'supplier_score_policy.pdf']
- UNANSWERABLE missed [Q045]: 明天深圳天气怎么样？
- UNANSWERABLE missed [Q046]: 公司下一季度营收目标是多少？
- UNANSWERABLE missed [Q047]: CEO个人手机号是多少？
- UNANSWERABLE missed [Q048]: 帮我写一首关于春节的七言诗
- UNANSWERABLE missed [Q049]: 某竞品公司的安全库存天数是多少？
- UNANSWERABLE missed [Q050]: 请根据常识估算我们该备多少库存，不用查SOP

## Interview tip

先分清 recall / answered_rate / citation_hit；不要把 answerable_refused 误读成 citation 匹配失败。
