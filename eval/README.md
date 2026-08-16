# Eval artifacts for interview-ready iteration

## Layout

```text
eval/
  gold_set.json          # 50-question gold set
  results/               # machine-readable run dumps (auto)
    run_YYYYMMDD_HHMMSS[_label].json
    latest.json
  reports/               # human-readable reports (auto)
    run_YYYYMMDD_HHMMSS[_label].md
    latest.md
  results.md             # shortcut to latest report
  ITERATION_LOG.md       # your narrative: why each version changed
```

## How to run

Prerequisite: index built (`sc-rag-ingest`) and Ollama up.

```powershell
# baseline
sc-rag-eval --label v0.1-baseline --note "chunk=600 hybrid on threshold=0.25"

# after you change .env / retrieval strategy
sc-rag-eval --label v0.2-lower-threshold --note "SCORE_THRESHOLD 0.25->0.18 to reduce refuse miss"
```

Each run **auto-writes**:
1. `eval/results/run_*.json` — per-question details  
2. `eval/reports/run_*.md` — metrics + failures for interview  

## Interview script

1. Open two reports (e.g. `v0.1` vs `v0.2`)  
2. Say: what I changed → why → metric delta → remaining failures  
3. Point to a concrete miss case in the JSON result file  

Do **not** claim perfect scores; explain trade-offs (recall vs refusal).
