from app.ai.providers.openai import OpenAIProvider
from app.core.config import get_settings
from app.core.exceptions import BusinessException


class DeepSeekProvider(OpenAIProvider):
    provider_name = "deepseek"
    model_name = "deepseek-chat"
    api_base_url = "https://api.deepseek.com/chat/completions"

    def __init__(self, *, api_key: str | None = None, model_name: str | None = None):
        settings = get_settings()
        resolved_api_key = api_key or settings.deepseek_api_key
        if not resolved_api_key:
            raise BusinessException("DeepSeek API key is not configured.")
        super().__init__(api_key=resolved_api_key, model_name=model_name or self.model_name)
