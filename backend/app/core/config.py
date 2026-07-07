from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "LifeInbox AI"
    app_version: str = "0.1.0"
    app_env: str = Field(default="development", validation_alias=AliasChoices("APP_ENV", "ENV"))
    app_host: str = Field(default="0.0.0.0", validation_alias=AliasChoices("APP_HOST", "HOST"))
    app_port: int = Field(default=8000, validation_alias=AliasChoices("APP_PORT", "PORT"))
    database_url: str = Field(
        default="sqlite+pysqlite:///./lifeinbox.db",
        validation_alias=AliasChoices("DATABASE_URL", "APP_DATABASE_URL"),
    )
    redis_url: str = Field(
        default="redis://localhost:6379/0",
        validation_alias=AliasChoices("REDIS_URL", "APP_REDIS_URL"),
    )
    jwt_secret_key: str = Field(
        default="change-me",
        validation_alias=AliasChoices("JWT_SECRET_KEY", "APP_JWT_SECRET"),
    )
    jwt_algorithm: str = Field(
        default="HS256",
        validation_alias=AliasChoices("JWT_ALGORITHM", "APP_JWT_ALGORITHM"),
    )
    access_token_expire_minutes: int = Field(
        default=1440,
        validation_alias=AliasChoices("ACCESS_TOKEN_EXPIRE_MINUTES", "APP_JWT_EXPIRE_MINUTES"),
    )
    openai_api_key: str | None = Field(default=None, validation_alias=AliasChoices("OPENAI_API_KEY"))
    deepseek_api_key: str | None = Field(default=None, validation_alias=AliasChoices("DEEPSEEK_API_KEY"))
    qwen_api_key: str | None = Field(default=None, validation_alias=AliasChoices("QWEN_API_KEY"))
    embedding_provider: str = Field(
        default="mock",
        validation_alias=AliasChoices("EMBEDDING_PROVIDER", "APP_EMBEDDING_PROVIDER"),
    )
    openai_embedding_model: str = Field(
        default="text-embedding-3-small",
        validation_alias=AliasChoices("OPENAI_EMBEDDING_MODEL", "APP_OPENAI_EMBEDDING_MODEL"),
    )
    upload_dir: str = Field(
        default="./uploads",
        validation_alias=AliasChoices("UPLOAD_DIR", "APP_UPLOAD_DIR"),
    )
    cors_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:5173", "http://127.0.0.1:5173"],
        validation_alias=AliasChoices("CORS_ORIGINS", "APP_CORS_ORIGINS"),
    )
    llm_provider: str = Field(default="deepseek", validation_alias=AliasChoices("LLM_PROVIDER", "APP_LLM_PROVIDER"))
    vector_store_provider: str = Field(
        default="chroma",
        validation_alias=AliasChoices("VECTOR_STORE_PROVIDER", "APP_VECTOR_STORE_PROVIDER"),
    )
    vector_store_path: str = Field(
        default="./.vector-store",
        validation_alias=AliasChoices("VECTOR_STORE_PATH", "APP_VECTOR_STORE_PATH"),
    )
    task_always_eager: bool = Field(
        default=False,
        validation_alias=AliasChoices("TASK_ALWAYS_EAGER", "APP_TASK_ALWAYS_EAGER"),
    )
    async_tasks_enabled: bool = Field(
        default=False,
        validation_alias=AliasChoices("ASYNC_TASKS_ENABLED", "APP_ASYNC_TASKS_ENABLED"),
    )
    auto_create_tables: bool = Field(
        default=False,
        validation_alias=AliasChoices("AUTO_CREATE_TABLES", "APP_AUTO_CREATE_TABLES"),
    )
    cache_ttl_seconds: int = Field(
        default=120,
        validation_alias=AliasChoices("CACHE_TTL_SECONDS", "APP_CACHE_TTL_SECONDS"),
    )

    @property
    def upload_path(self) -> Path:
        return Path(self.upload_dir)


@lru_cache
def get_settings() -> Settings:
    return Settings()
