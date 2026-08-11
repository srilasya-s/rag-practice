from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, EmailStr, Field


class JobStatus(StrEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class TokenRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class UserResponse(BaseModel):
    email: EmailStr
    full_name: str


class DocumentUploadResponse(BaseModel):
    document_id: str
    filename: str
    status: JobStatus
    message: str


class DocumentStatusResponse(BaseModel):
    document_id: str
    filename: str
    status: JobStatus
    chunk_count: int = 0
    error: str | None = None
    created_at: datetime
    updated_at: datetime


class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000)
    top_k: int = Field(default=5, ge=1, le=20)
    document_ids: list[str] | None = None


class SearchResult(BaseModel):
    chunk_id: str
    document_id: str
    filename: str
    content: str
    score: float
    metadata: dict[str, Any] = Field(default_factory=dict)


class SearchResponse(BaseModel):
    query: str
    results: list[SearchResult]
    total: int


class Citation(BaseModel):
    chunk_id: str
    document_id: str
    filename: str
    excerpt: str
    score: float


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=4000)
    top_k: int = Field(default=5, ge=1, le=20)
    document_ids: list[str] | None = None


class ChatResponse(BaseModel):
    answer: str
    citations: list[Citation]
    model: str


class HealthResponse(BaseModel):
    status: str
    app: str
    environment: str
    vector_store: str
    openai_configured: bool
