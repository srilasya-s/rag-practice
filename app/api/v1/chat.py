from fastapi import APIRouter, Depends
from sse_starlette.sse import EventSourceResponse

from app.config import settings
from app.core.exceptions import AppError
from app.dependencies import get_current_user_email, get_rag_service, handle_app_error
from app.models.schemas import ChatRequest, ChatResponse
from app.services.rag import RAGService

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
async def chat(
    payload: ChatRequest,
    _: str = Depends(get_current_user_email),
    rag: RAGService = Depends(get_rag_service),
) -> ChatResponse:
    try:
        answer, citations = await rag.answer(
            question=payload.question,
            top_k=payload.top_k,
            document_ids=payload.document_ids,
        )
    except AppError as exc:
        raise handle_app_error(exc) from exc

    return ChatResponse(answer=answer, citations=citations, model=settings.openai_chat_model)


@router.post("/stream")
async def chat_stream(
    payload: ChatRequest,
    _: str = Depends(get_current_user_email),
    rag: RAGService = Depends(get_rag_service),
):
    try:
        return EventSourceResponse(
            rag.stream_answer(
                question=payload.question,
                top_k=payload.top_k,
                document_ids=payload.document_ids,
            ),
            media_type="text/event-stream",
        )
    except AppError as exc:
        raise handle_app_error(exc) from exc
