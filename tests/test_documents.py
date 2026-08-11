import asyncio

import pytest
from httpx import AsyncClient

from app.models.schemas import JobStatus


@pytest.mark.asyncio
async def test_upload_and_ingest_document(client: AsyncClient, auth_headers: dict):
    content = b"# Test Doc\n\nFastAPI RAG platforms use vector search and LLM generation."
    files = {"file": ("test.md", content, "text/markdown")}

    response = await client.post(
        "/api/v1/documents/upload",
        headers=auth_headers,
        files=files,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == JobStatus.PENDING
    document_id = data["document_id"]

    # Poll until ingestion completes
    for _ in range(20):
        status_response = await client.get(
            f"/api/v1/documents/{document_id}",
            headers=auth_headers,
        )
        status_data = status_response.json()
        if status_data["status"] in (JobStatus.COMPLETED, JobStatus.FAILED):
            break
        await asyncio.sleep(0.1)

    assert status_data["status"] == JobStatus.COMPLETED
    assert status_data["chunk_count"] > 0


@pytest.mark.asyncio
async def test_reject_unsupported_file(client: AsyncClient, auth_headers: dict):
    files = {"file": ("bad.exe", b"binary", "application/octet-stream")}
    response = await client.post(
        "/api/v1/documents/upload",
        headers=auth_headers,
        files=files,
    )
    assert response.status_code == 422
