# AI RAG Platform — Sample Knowledge Base

This document describes the enterprise RAG (Retrieval-Augmented Generation) platform.

## Architecture Overview

The platform follows a layered architecture:
- API Layer: FastAPI routes with JWT authentication
- Service Layer: Document ingestion, embedding, RAG orchestration
- Infrastructure Layer: ChromaDB vector store, OpenAI embeddings and chat

## Document Ingestion Pipeline

1. User uploads PDF, TXT, or Markdown files via REST API
2. Background job extracts text and splits into overlapping chunks
3. Chunks are embedded using OpenAI text-embedding-3-small
4. Vectors are stored in ChromaDB with metadata (document_id, filename, chunk_index)

## RAG Query Flow

1. User question is embedded using the same embedding model
2. Vector similarity search retrieves top-k relevant chunks
3. Retrieved context is injected into the LLM prompt
4. GPT-4o-mini generates an answer grounded in the context
5. Citations reference source documents and chunk excerpts

## Production Considerations

- Rate limiting protects against abuse (60 req/min default)
- Async ingestion prevents blocking upload requests
- SSE streaming enables real-time token delivery to clients
- Health endpoint monitors vector store and OpenAI configuration

## Chunking Strategy

Default chunk size is 800 characters with 150 character overlap.
This balances retrieval precision with sufficient context for the LLM.

## Security

- JWT bearer tokens for API authentication
- File type validation and size limits (10MB default)
- Answers constrained to provided context to reduce hallucination
