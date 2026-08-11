from openai import AsyncOpenAI

from app.config import settings
from app.core.exceptions import AppError


class EmbeddingService:
    def __init__(self) -> None:
        if not settings.openai_api_key:
            raise AppError("OPENAI_API_KEY is not configured", status_code=503)
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_embedding_model

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        response = await self.client.embeddings.create(
            model=self.model,
            input=texts,
        )
        return [item.embedding for item in response.data]

    async def embed_query(self, query: str) -> list[float]:
        embeddings = await self.embed_texts([query])
        return embeddings[0]
