"""Ask routes: sync + SSE."""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from sc_knowledge_rag.api.deps import container_dep
from sc_knowledge_rag.api.schemas import AskRequest, AskResponse
from sc_knowledge_rag.container import Container
from sc_knowledge_rag.core.exceptions import IndexNotReadyError, OllamaUnavailableError

router = APIRouter(tags=["ask"])


@router.post("/ask_sync", response_model=AskResponse)
def ask_sync(body: AskRequest, container: Container = Depends(container_dep)) -> AskResponse:
    try:
        result = container.rag.ask(body.message, mode=body.mode)
    except IndexNotReadyError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except OllamaUnavailableError as exc:
        raise HTTPException(status_code=503, detail=f"Ollama unavailable: {exc}") from exc
    return AskResponse(**result.model_dump())


@router.post("/ask")
def ask_stream(
    body: AskRequest,
    container: Container = Depends(container_dep),
) -> StreamingResponse:
    def event_generator():
        try:
            for token in container.rag.ask_stream(body.message, mode=body.mode):
                yield f"data: {json.dumps({'token': token}, ensure_ascii=False)}\n\n"
            yield "data: [DONE]\n\n"
        except IndexNotReadyError as exc:
            payload = {"error": str(exc)}
            yield f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"
        except OllamaUnavailableError as exc:
            payload = {"error": f"Ollama unavailable: {exc}"}
            yield f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")
