from typing import Any
from uuid import uuid4

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.config import settings
from app.models.schemas import SearchResult


class VectorStore:
    def __init__(self) -> None:
        self.client = chromadb.PersistentClient(
            path=settings.chroma_persist_dir,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self.collection = self.client.get_or_create_collection(
            name=settings.chroma_collection,
            metadata={"hnsw:space": "cosine"},
        )

    def add_chunks(
        self,
        document_id: str,
        filename: str,
        chunks: list[str],
        embeddings: list[list[float]],
        extra_metadata: dict[str, Any] | None = None,
    ) -> list[str]:
        chunk_ids = [f"{document_id}:{i}" for i in range(len(chunks))]
        metadatas = []
        for i, chunk in enumerate(chunks):
            metadata = {
                "document_id": document_id,
                "filename": filename,
                "chunk_index": i,
                "char_count": len(chunk),
            }
            if extra_metadata:
                metadata.update(extra_metadata)
            metadatas.append(metadata)

        self.collection.add(
            ids=chunk_ids,
            documents=chunks,
            embeddings=embeddings,
            metadatas=metadatas,
        )
        return chunk_ids

    def delete_document(self, document_id: str) -> None:
        existing = self.collection.get(where={"document_id": document_id})
        if existing["ids"]:
            self.collection.delete(ids=existing["ids"])

    def search(
        self,
        query_embedding: list[float],
        top_k: int = 5,
        document_ids: list[str] | None = None,
    ) -> list[SearchResult]:
        where: dict[str, Any] | None = None
        if document_ids:
            where = {"document_id": {"$in": document_ids}}

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=where,
            include=["documents", "metadatas", "distances"],
        )

        search_results: list[SearchResult] = []
        if not results["ids"] or not results["ids"][0]:
            return search_results

        for chunk_id, doc, metadata, distance in zip(
            results["ids"][0],
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
            strict=True,
        ):
            score = max(0.0, 1.0 - float(distance))
            search_results.append(
                SearchResult(
                    chunk_id=chunk_id,
                    document_id=metadata["document_id"],
                    filename=metadata["filename"],
                    content=doc,
                    score=round(score, 4),
                    metadata=metadata,
                )
            )
        return search_results

    def count_chunks(self, document_id: str) -> int:
        results = self.collection.get(where={"document_id": document_id})
        return len(results["ids"])

    def health_check(self) -> str:
        self.collection.count()
        return "ok"


def generate_document_id() -> str:
    return str(uuid4())
