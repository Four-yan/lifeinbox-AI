from app.ai.embeddings.base import BaseEmbeddingProvider
from app.ai.embeddings.mock import MockEmbeddingProvider
from app.ai.embeddings.openai import OpenAIEmbeddingProvider
from app.core.config import get_settings


def build_embedding_provider() -> BaseEmbeddingProvider:
    settings = get_settings()
    provider_name = settings.embedding_provider.strip().lower()
    if provider_name == "openai":
        return OpenAIEmbeddingProvider()
    return MockEmbeddingProvider()


__all__ = ["BaseEmbeddingProvider", "MockEmbeddingProvider", "OpenAIEmbeddingProvider", "build_embedding_provider"]
