.PHONY: install lint test ingest run-api run-ui eval docker-up

install:
	python -m pip install -e ".[dev]"

lint:
	ruff check src tests
	ruff format --check src tests

test:
	pytest -q

ingest:
	sc-rag-ingest

run-api:
	uvicorn sc_knowledge_rag.api.app:app --reload --host 0.0.0.0 --port 8000

run-ui:
	streamlit run src/sc_knowledge_rag/ui/streamlit_app.py

eval:
	sc-rag-eval --label local --note "makefile eval"

docker-up:
	docker compose up --build
