import asyncio
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from datetime import UTC, datetime

import structlog
from openai import AsyncOpenAI

from app.config import settings
from app.core.exceptions import AppError, NotFoundError
from app.models.schemas import Citation, JobStatus, SearchResult
from app.services.document_processor import DocumentProcessor
from app.services.embeddings import EmbeddingService
from app.services.vector_store import VectorStore

logger = structlog.get_logger(__name__)


@dataclass
class DocumentRecord:
    document_id: str
    filename: str
    status: JobStatus
    chunk_count: int = 0
    error: str | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))


class JobQueue:
    """In-memory async job queue — swap for Celery/RQ/Redis in production."""

    def __init__(self) -> None:
        self._documents: dict[str, DocumentRecord] = {}
        self._lock = asyncio.Lock()

    async def create(self, document_id: str, filename: str) -> DocumentRecord:
        async with self._lock:
            record = DocumentRecord(document_id=document_id, filename=filename, status=JobStatus.PENDING)
            self._documents[document_id] = record
            return record

    async def update(self, document_id: str, **kwargs) -> DocumentRecord:
        async with self._lock:
            record = self._documents.get(document_id)
            if not record:
                raise NotFoundError(f"Document {document_id} not found")
            for key, value in kwargs.items():
                setattr(record, key, value)
            record.updated_at = datetime.now(UTC)
            return record

    async def get(self, document_id: str) -> DocumentRecord:
        async with self._lock:
            record = self._documents.get(document_id)
            if not record:
                raise NotFoundError(f"Document {document_id} not found")
            return record

    async def list_all(self) -> list[DocumentRecord]:
        async with self._lock:
            return list(self._documents.values())


class IngestionService:
    def __init__(
        self,
        processor: DocumentProcessor,
        embeddings: EmbeddingService,
        vector_store: VectorStore,
        job_queue: JobQueue,
    ) -> None:
        self.processor = processor
        self.embeddings = embeddings
        self.vector_store = vector_store
        self.job_queue = job_queue

    async def enqueue_ingestion(self, document_id: str, filename: str, content: bytes) -> None:
        asyncio.create_task(self._process_document(document_id, filename, content))

    async def _process_document(self, document_id: str, filename: str, content: bytes) -> None:
        await self.job_queue.update(document_id, status=JobStatus.PROCESSING)
        try:
            text = self.processor.extract_text(filename, content)
            chunks = self.processor.chunk_text(
                text,
                chunk_size=settings.chunk_size,
                chunk_overlap=settings.chunk_overlap,
            )
            if not chunks:
                raise AppError("No text chunks produced from document")

            chunk_texts = [c.content for c in chunks]
            embeddings = await self.embeddings.embed_texts(chunk_texts)
            self.vector_store.add_chunks(document_id, filename, chunk_texts, embeddings)

            await self.job_queue.update(
                document_id,
                status=JobStatus.COMPLETED,
                chunk_count=len(chunks),
            )
            logger.info("document_ingested", document_id=document_id, chunks=len(chunks))
        except Exception as exc:
            await self.job_queue.update(
                document_id,
                status=JobStatus.FAILED,
                error=str(exc),
            )
            logger.exception("document_ingestion_failed", document_id=document_id)


class RAGService:
    SYSTEM_PROMPT = """You are a helpful enterprise assistant. Answer questions using ONLY the provided context.
If the context is insufficient, say you don't have enough information — do not invent facts.
Cite sources by referring to the document filename when relevant.
Keep answers concise and actionable."""

    def __init__(
        self,
        embeddings: EmbeddingService,
        vector_store: VectorStore,
    ) -> None:
        if not settings.openai_api_key:
            raise AppError("OPENAI_API_KEY is not configured", status_code=503)
        self.embeddings = embeddings
        self.vector_store = vector_store
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_chat_model

    async def search(
        self,
        query: str,
        top_k: int = 5,
        document_ids: list[str] | None = None,
    ) -> list[SearchResult]:
        query_embedding = await self.embeddings.embed_query(query)
        return self.vector_store.search(query_embedding, top_k=top_k, document_ids=document_ids)

    def _build_context(self, results: list[SearchResult]) -> tuple[str, list[Citation]]:
        citations: list[Citation] = []
        context_blocks: list[str] = []

        for i, result in enumerate(results, start=1):
            excerpt = result.content[:300] + ("..." if len(result.content) > 300 else "")
            citations.append(
                Citation(
                    chunk_id=result.chunk_id,
                    document_id=result.document_id,
                    filename=result.filename,
                    excerpt=excerpt,
                    score=result.score,
                )
            )
            context_blocks.append(
                f"[Source {i}] File: {result.filename}\nContent: {result.content}"
            )

        return "\n\n".join(context_blocks), citations

    async def answer(self, question: str, top_k: int = 5, document_ids: list[str] | None = None) -> tuple[str, list[Citation]]:
        results = await self.search(question, top_k=top_k, document_ids=document_ids)
        context, citations = self._build_context(results)

        if not context:
            return "I couldn't find relevant information in the uploaded documents.", []

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": self.SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": f"Context:\n{context}\n\nQuestion: {question}",
                },
            ],
            temperature=0.2,
        )
        answer = response.choices[0].message.content or ""
        return answer, citations

    async def stream_answer(
        self,
        question: str,
        top_k: int = 5,
        document_ids: list[str] | None = None,
    ) -> AsyncIterator[str]:
        results = await self.search(question, top_k=top_k, document_ids=document_ids)
        context, citations = self._build_context(results)

        yield f"event: citations\ndata: {self._serialize_citations(citations)}\n\n"

        if not context:
            yield "event: token\ndata: I couldn't find relevant information in the uploaded documents.\n\n"
            yield "event: done\ndata: [DONE]\n\n"
            return

        stream = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": self.SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": f"Context:\n{context}\n\nQuestion: {question}",
                },
            ],
            temperature=0.2,
            stream=True,
        )

        async for chunk in stream:
            delta = chunk.choices[0].delta.content
            if delta:
                yield f"event: token\ndata: {delta}\n\n"

        yield "event: done\ndata: [DONE]\n\n"

    @staticmethod
    def _serialize_citations(citations: list[Citation]) -> str:
        import json

        return json.dumps([c.model_dump() for c in citations])
