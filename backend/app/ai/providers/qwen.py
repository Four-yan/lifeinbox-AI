from app.ai.providers.openai import OpenAIProvider
from app.core.config import get_settings
from app.core.exceptions import BusinessException


class QwenProvider(OpenAIProvider):
    provider_name = "qwen"
    model_name = "qwen-plus"
    api_base_url = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"

    def __init__(self, *, api_key: str | None = None, model_name: str | None = None):
        settings = get_settings()
        resolved_api_key = api_key or settings.qwen_api_key
        if not resolved_api_key:
            raise BusinessException("Qwen API key is not configured.")
        super().__init__(api_key=resolved_api_key, model_name=model_name or self.model_name)
