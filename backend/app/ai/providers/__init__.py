from app.ai.providers.base import BaseLLMProvider, LLMChatJSONResult
from app.ai.providers.deepseek import DeepSeekProvider
from app.ai.providers.openai import OpenAIProvider
from app.ai.providers.qwen import QwenProvider
from app.core.config import get_settings
from app.core.exceptions import BusinessException

PROVIDER_MAP = {
    "openai": OpenAIProvider,
    "deepseek": DeepSeekProvider,
    "qwen": QwenProvider,
}


def build_provider() -> BaseLLMProvider:
    settings = get_settings()
    provider_name = settings.llm_provider.strip().lower()
    provider_cls = PROVIDER_MAP.get(provider_name)
    if provider_cls is None:
        raise BusinessException(f"Unsupported LLM provider: {settings.llm_provider}")
    return provider_cls()


__all__ = [
    "BaseLLMProvider",
    "LLMChatJSONResult",
    "OpenAIProvider",
    "DeepSeekProvider",
    "QwenProvider",
    "build_provider",
]
