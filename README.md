# SC Knowledge RAG

Enterprise-style supply-chain knowledge RAG for PMC SOPs / lead-time / MOQ / supplier policies.

**Stack:** Python 3.11+ · Ollama (`qwen2.5:7b` + `nomic-embed-text`) · Chroma · BM25+RRF · FastAPI · Streamlit · Docker

## Architecture (layered)

```text
api/            HTTP adapters (FastAPI routes + schemas)
services/       Use-cases (ingest / retrieval / rag)
adapters/       Infra (Ollama, Chroma, BM25, SQLite)
domain/         Pure models
core/           Config, logging, exceptions
ui/             Streamlit client
```

Package lives under `src/sc_knowledge_rag` (src-layout).

## Quickstart

```bash
ollama pull qwen2.5:7b
ollama pull nomic-embed-text

python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
copy .env.example .env

python scripts/generate_samples.py
sc-rag-ingest
make run-api
# other terminal
make run-ui
```

- API docs: http://127.0.0.1:8000/docs  
- UI: http://127.0.0.1:8501  

## API

| Endpoint | Description |
|---|---|
| `GET /health` | Liveness + index size |
| `POST /ask_sync` | Q&A with citations |
| `POST /ask` | SSE stream |
| `POST /feedback` | thumbs up/down |

## Eval (versioned, for interview)

50-question gold set. Each run auto-writes:

- `eval/results/run_*.json` — per-question details  
- `eval/reports/run_*.md` — metrics + failures  

```powershell
sc-rag-eval --label v0.1-baseline --note "initial hybrid baseline"
```

See `eval/README.md` and `eval/ITERATION_LOG.md`.

## Quality gates

```bash
make lint
make test
make eval
```

## Learn by reading (suggested order)

1. `services/rag_service.py` — refuse + cite  
2. `services/retrieval_service.py` — hybrid + RRF  
3. `services/ingest_service.py` — load/chunk/embed  
4. `adapters/llm/ollama_client.py` — external IO boundary  
5. `api/app.py` + `api/routes/*` — HTTP surface  

## Your homework

- Edit SOPs under `data/raw/` with your PMC wording  
- Tune `CHUNK_SIZE` / `SCORE_THRESHOLD` in `.env`  
- Run labeled evals and fill `eval/ITERATION_LOG.md` after each change  
- Compare two `eval/reports/run_*.md` in interviews  

## Docker

Host must run Ollama. Then:

```bash
docker compose up --build
```
