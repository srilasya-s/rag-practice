from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient

from app.models.schemas import SearchResult


@pytest.mark.asyncio
async def test_semantic_search(client: AsyncClient, auth_headers: dict):
    mock_results = [
        SearchResult(
            chunk_id="doc:0",
            document_id="doc-1",
            filename="test.md",
            content="RAG uses retrieval and generation.",
            score=0.92,
        )
    ]

    with patch(
        "app.services.rag.RAGService.search",
        new=AsyncMock(return_value=mock_results),
    ):
        response = await client.post(
            "/api/v1/search",
            headers=auth_headers,
            json={"query": "What is RAG?", "top_k": 3},
        )

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["results"][0]["filename"] == "test.md"


@pytest.mark.asyncio
async def test_chat_answer(client: AsyncClient, auth_headers: dict):
    with patch(
        "app.services.rag.RAGService.answer",
        new=AsyncMock(return_value=("RAG combines search with LLMs.", [])),
    ):
        response = await client.post(
            "/api/v1/chat",
            headers=auth_headers,
            json={"question": "Explain RAG"},
        )

    assert response.status_code == 200
    assert "RAG" in response.json()["answer"]
