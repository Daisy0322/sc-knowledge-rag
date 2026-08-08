"""Feedback route."""

from fastapi import APIRouter, Depends

from sc_knowledge_rag.api.deps import container_dep
from sc_knowledge_rag.api.schemas import FeedbackRequest
from sc_knowledge_rag.container import Container
from sc_knowledge_rag.domain.models import FeedbackRecord

router = APIRouter(tags=["feedback"])


@router.post("/feedback")
def create_feedback(
    body: FeedbackRequest,
    container: Container = Depends(container_dep),
) -> dict[str, int | str]:
    row_id = container.feedback.add(
        FeedbackRecord(
            question=body.question,
            answer=body.answer,
            rating=body.rating,
            comment=body.comment,
        )
    )
    return {"id": row_id, "status": "ok"}
