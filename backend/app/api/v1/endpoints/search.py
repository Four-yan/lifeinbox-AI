from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_db_session
from app.models.user import User
from app.schemas.common import ApiResponse
from app.schemas.search import AskRequest, RagAnswerResponse, RebuildIndexResponse, SearchRequest, SearchSource
from app.services.search_service import SearchService

router = APIRouter()


@router.post("/semantic", response_model=ApiResponse[list[SearchSource]])
def semantic_search(
    payload: SearchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    results = SearchService(db).semantic_search(current_user, payload.query, top_k=payload.top_k)
    return ApiResponse(message="Semantic search completed successfully.", data=results)


@router.post("/ask", response_model=ApiResponse[RagAnswerResponse])
def ask_history(
    payload: AskRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    answer = SearchService(db).rag_answer(current_user, payload.question, top_k=payload.top_k)
    return ApiResponse(message="RAG answer generated successfully.", data=answer)


@router.post("/rebuild-index", response_model=ApiResponse[RebuildIndexResponse])
def rebuild_index(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    result = SearchService(db).rebuild_user_index(current_user)
    return ApiResponse(message="Vector index rebuilt successfully.", data=result)
