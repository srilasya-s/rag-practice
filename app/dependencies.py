from functools import lru_cache

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

from app.core.exceptions import AppError
from app.core.security import DEMO_USERS, decode_access_token
from app.services.document_processor import DocumentProcessor
from app.services.embeddings import EmbeddingService
from app.services.rag import IngestionService, JobQueue, RAGService
from app.services.vector_store import VectorStore

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")


@lru_cache
def get_job_queue() -> JobQueue:
    return JobQueue()


@lru_cache
def get_vector_store() -> VectorStore:
    return VectorStore()


@lru_cache
def get_document_processor() -> DocumentProcessor:
    return DocumentProcessor()


@lru_cache
def get_embedding_service() -> EmbeddingService:
    return EmbeddingService()


def get_ingestion_service(
    processor: DocumentProcessor = Depends(get_document_processor),
    embeddings: EmbeddingService = Depends(get_embedding_service),
    vector_store: VectorStore = Depends(get_vector_store),
    job_queue: JobQueue = Depends(get_job_queue),
) -> IngestionService:
    return IngestionService(processor, embeddings, vector_store, job_queue)


def get_rag_service(
    embeddings: EmbeddingService = Depends(get_embedding_service),
    vector_store: VectorStore = Depends(get_vector_store),
) -> RAGService:
    return RAGService(embeddings, vector_store)


async def get_current_user_email(token: str = Depends(oauth2_scheme)) -> str:
    email = decode_access_token(token)
    if not email or email not in DEMO_USERS:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return email


def handle_app_error(exc: AppError) -> HTTPException:
    return HTTPException(status_code=exc.status_code, detail=exc.message)
