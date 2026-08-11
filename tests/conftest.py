import os
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

# Set test env before importing app
os.environ.setdefault("OPENAI_API_KEY", "test-key")
os.environ.setdefault("SECRET_KEY", "test-secret-key")
os.environ.setdefault("CHROMA_PERSIST_DIR", "./test_chroma_data")

from app.main import app  # noqa: E402


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture
async def auth_headers(client: AsyncClient):
    response = await client.post(
        "/api/v1/auth/token",
        json={"email": "engineer@company.com", "password": "demo1234"},
    )
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(autouse=True)
def mock_openai():
    async def mock_embeddings_create(**kwargs):
        inputs = kwargs.get("input", [])
        if isinstance(inputs, str):
            inputs = [inputs]
        return MagicMock(
            data=[MagicMock(embedding=[0.1] * 8) for _ in inputs]
        )

    with patch("app.services.embeddings.AsyncOpenAI") as embed_client, patch(
        "app.services.rag.AsyncOpenAI"
    ) as chat_client:
        embed_instance = MagicMock()
        embed_instance.embeddings.create = AsyncMock(side_effect=mock_embeddings_create)
        embed_client.return_value = embed_instance

        chat_instance = MagicMock()
        chat_instance.chat.completions.create = AsyncMock(
            return_value=MagicMock(
                choices=[MagicMock(message=MagicMock(content="Test answer from RAG"))]
            )
        )
        chat_client.return_value = chat_instance
        yield
