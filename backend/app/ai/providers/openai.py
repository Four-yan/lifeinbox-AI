from __future__ import annotations

from typing import Any

import httpx

from app.ai.providers.base import BaseLLMProvider, LLMChatJSONResult
from app.core.config import get_settings
from app.core.exceptions import BusinessException


class OpenAIProvider(BaseLLMProvider):
    provider_name = "openai"
    model_name = "gpt-4o-mini"
    api_base_url = "https://api.openai.com/v1/chat/completions"

    def __init__(self, *, api_key: str | None = None, model_name: str | None = None):
        settings = get_settings()
        self.api_key = api_key or settings.openai_api_key
        self.model_name = model_name or self.model_name
        if not self.api_key:
            raise BusinessException("OpenAI API key is not configured.")

    def chat_json(self, prompt: str) -> LLMChatJSONResult:
        payload = {
            "model": self.model_name,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": "You are a precise information extraction assistant."},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.1,
        }

        response = self._post_json(payload)
        message = response["choices"][0]["message"]["content"]
        usage = response.get("usage", {})
        return LLMChatJSONResult(
            content=message,
            input_tokens=usage.get("prompt_tokens", 0),
            output_tokens=usage.get("completion_tokens", 0),
            raw_response=response,
        )

    def _post_json(self, payload: dict[str, Any]) -> dict[str, Any]:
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
            return response.json()
