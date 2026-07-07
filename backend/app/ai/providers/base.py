from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class LLMChatJSONResult:
    content: str
    input_tokens: int = 0
    output_tokens: int = 0
    raw_response: dict[str, Any] | None = None


class BaseLLMProvider(ABC):
    provider_name: str
    model_name: str

    @abstractmethod
    def chat_json(self, prompt: str) -> LLMChatJSONResult:
        raise NotImplementedError
