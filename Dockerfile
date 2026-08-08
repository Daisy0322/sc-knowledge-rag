FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

COPY pyproject.toml README.md ./
COPY src ./src
COPY data/raw ./data/raw
COPY eval ./eval

RUN pip install --upgrade pip && pip install -e .

EXPOSE 8000 8501

CMD ["uvicorn", "sc_knowledge_rag.api.app:app", "--host", "0.0.0.0", "--port", "8000"]
