from __future__ import annotations

import httpx

from app.ai.embeddings.base import BaseEmbeddingProvider
from app.core.config import get_settings
from app.core.exceptions import BusinessException


class OpenAIEmbeddingProvider(BaseEmbeddingProvider):
    provider_name = "openai"
    api_base_url = "https://api.openai.com/v1/embeddings"

    def __init__(self):
        settings = get_settings()
        self.api_key = settings.openai_api_key
        self.model_name = settings.openai_embedding_model
        if not self.api_key:
            raise BusinessException("OpenAI API key is not configured for embeddings.")

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        payload = {
            "model": self.model_name,
            "input": texts,
        }
        with httpx.Client(timeout=60.0) as client:
            response = client.post(
                self.api_base_url,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
            )
            response.raise_for_status()
            data = response.json()["data"]
        return [entry["embedding"] for entry in sorted(data, key=lambda item: item["index"])]
