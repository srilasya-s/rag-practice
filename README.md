# AI RAG Platform

Production-style **Retrieval-Augmented Generation (RAG) API** built with FastAPI — the same architecture pattern used at companies building document intelligence, internal knowledge bases, and AI copilots.

## What you'll learn (interview-ready)

| Pattern | Where in this project |
|---------|----------------------|
| Layered architecture (API → Service → Infra) | `app/api/`, `app/services/` |
| Async document ingestion pipeline | `IngestionService` + background tasks |
| Vector search with embeddings | `EmbeddingService` + `VectorStore` (ChromaDB) |
| RAG with citations | `RAGService.answer()` / `stream_answer()` |
| Real-time streaming (SSE) | `POST /api/v1/chat/stream` |
| JWT authentication | `app/core/security.py` |
| Dependency injection | FastAPI `Depends()` in `dependencies.py` |
| Rate limiting | SlowAPI in `main.py` |
| Health checks | `GET /health` |
| Docker deployment | `Dockerfile`, `docker-compose.yml` |

## Architecture

```
Client → FastAPI (JWT auth, rate limit)
           ├── POST /documents/upload  → async ingestion job
           │     extract → chunk → embed → ChromaDB
           ├── POST /search            → semantic retrieval
           └── POST /chat[/stream]     → RAG (retrieve + generate)
```

## Quick start

### 1. Setup

```powershell
cd C:\Users\SLSiripuram\Projects\ai-rag-platform
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

Edit `.env` and set your `OPENAI_API_KEY`.

### 2. Run

```powershell
uvicorn app.main:app --reload --port 8000
```

Open **http://localhost:8000/docs** for interactive Swagger UI.

### 3. Demo credentials

- **Email:** `engineer@company.com`
- **Password:** `demo1234`

## API walkthrough

### Authenticate

```bash
curl -X POST http://localhost:8000/api/v1/auth/token \
  -H "Content-Type: application/json" \
  -d '{"email":"engineer@company.com","password":"demo1234"}'
```

### Upload a document

```bash
curl -X POST http://localhost:8000/api/v1/documents/upload \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "file=@sample_docs/platform_overview.md"
```

Poll status: `GET /api/v1/documents/{document_id}` until `status` is `completed`.

### Semantic search

```bash
curl -X POST http://localhost:8000/api/v1/search \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query":"How does the ingestion pipeline work?","top_k":3}'
```

### RAG chat (with citations)

```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"question":"What chunk size does the platform use?"}'
```

### Streaming chat (SSE)

```bash
curl -N -X POST http://localhost:8000/api/v1/chat/stream \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"question":"Explain the RAG query flow"}'
```

## Docker

```powershell
copy .env.example .env
# Set OPENAI_API_KEY in .env
docker compose up --build
```

## Tests

```powershell
pytest -v
```

## 15-day prep roadmap

Use this repo as your daily practice:

| Days | Focus |
|------|-------|
| 1–2 | Run the app, upload docs, trace the ingestion flow in code |
| 3–4 | Explain RAG end-to-end; modify chunk size/overlap and observe results |
| 5–6 | Add a new endpoint (e.g. delete document) — practice FastAPI patterns |
| 7–8 | Swap ChromaDB filter logic; understand metadata filtering |
| 9–10 | Implement re-ranking or hybrid search (BM25 + vectors) |
| 11–12 | Add observability: log retrieval scores, latency per stage |
| 13–14 | Practice system design: scale ingestion with Redis/Celery, multi-tenant collections |
| 15 | Mock interview: whiteboard this architecture from memory |

## Common interview questions this project covers

1. **What is RAG and why not fine-tune?** — Ground answers in private docs without retraining.
2. **How do you chunk documents?** — Size/overlap tradeoffs in `DocumentProcessor`.
3. **How do you reduce hallucinations?** — System prompt + context-only answers + citations.
4. **Sync vs async ingestion?** — Upload returns immediately; processing runs in background.
5. **How would you scale this?** — Celery workers, managed vector DB (Pinecone/Weaviate), caching embeddings.

## Project structure

```
app/
├── main.py              # FastAPI app, middleware, health
├── config.py            # Pydantic settings
├── dependencies.py      # DI wiring
├── api/v1/              # Route handlers
├── core/                # Auth, exceptions
├── models/schemas.py    # Request/response models
└── services/            # Business logic
    ├── document_processor.py
    ├── embeddings.py
    ├── vector_store.py
    └── rag.py
```

## License

MIT — use freely for interview prep.
