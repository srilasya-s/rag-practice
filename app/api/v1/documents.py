from fastapi import APIRouter, Depends, File, UploadFile

from app.config import settings
from app.core.exceptions import AppError, ValidationError
from app.dependencies import (
    get_current_user_email,
    get_ingestion_service,
    get_job_queue,
    handle_app_error,
)
from app.models.schemas import DocumentStatusResponse, DocumentUploadResponse, JobStatus
from app.services.rag import IngestionService, JobQueue
from app.services.vector_store import generate_document_id

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    _: str = Depends(get_current_user_email),
    ingestion: IngestionService = Depends(get_ingestion_service),
    job_queue: JobQueue = Depends(get_job_queue),
) -> DocumentUploadResponse:
    if not file.filename:
        raise handle_app_error(ValidationError("Filename is required"))

    content = await file.read()
    if len(content) > settings.max_upload_bytes:
        raise handle_app_error(
            ValidationError(f"File exceeds {settings.max_upload_mb}MB limit")
        )
    if not content:
        raise handle_app_error(ValidationError("Empty file uploaded"))

    ingestion.processor.validate_extension(file.filename)

    document_id = generate_document_id()
    await job_queue.create(document_id, file.filename)
    await ingestion.enqueue_ingestion(document_id, file.filename, content)

    return DocumentUploadResponse(
        document_id=document_id,
        filename=file.filename,
        status=JobStatus.PENDING,
        message="Document queued for ingestion",
    )


@router.get("", response_model=list[DocumentStatusResponse])
async def list_documents(
    _: str = Depends(get_current_user_email),
    job_queue: JobQueue = Depends(get_job_queue),
) -> list[DocumentStatusResponse]:
    records = await job_queue.list_all()
    return [
        DocumentStatusResponse(
            document_id=r.document_id,
            filename=r.filename,
            status=r.status,
            chunk_count=r.chunk_count,
            error=r.error,
            created_at=r.created_at,
            updated_at=r.updated_at,
        )
        for r in records
    ]


@router.get("/{document_id}", response_model=DocumentStatusResponse)
async def get_document_status(
    document_id: str,
    _: str = Depends(get_current_user_email),
    job_queue: JobQueue = Depends(get_job_queue),
) -> DocumentStatusResponse:
    try:
        record = await job_queue.get(document_id)
    except AppError as exc:
        raise handle_app_error(exc) from exc

    return DocumentStatusResponse(
        document_id=record.document_id,
        filename=record.filename,
        status=record.status,
        chunk_count=record.chunk_count,
        error=record.error,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )
