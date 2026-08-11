from fastapi import APIRouter, Depends

from app.core.exceptions import AppError
from app.dependencies import get_current_user_email, get_rag_service, handle_app_error
from app.models.schemas import SearchRequest, SearchResponse
from app.services.rag import RAGService

router = APIRouter(prefix="/search", tags=["search"])


@router.post("", response_model=SearchResponse)
async def semantic_search(
    payload: SearchRequest,
    _: str = Depends(get_current_user_email),
    rag: RAGService = Depends(get_rag_service),
) -> SearchResponse:
    try:
        results = await rag.search(
            query=payload.query,
            top_k=payload.top_k,
            document_ids=payload.document_ids,
        )
    except AppError as exc:
        raise handle_app_error(exc) from exc

    return SearchResponse(query=payload.query, results=results, total=len(results))
