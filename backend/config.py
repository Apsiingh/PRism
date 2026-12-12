from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    postgres_user: str = "prism"
    postgres_password: str = "prism_secret"
    postgres_db: str = "prism"
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    database_url: str = "postgresql+asyncpg://prism:prism_secret@localhost:5432/prism"
    asyncpg_dsn: str = "postgresql://prism:prism_secret@localhost:5432/prism"

    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_url: str = "redis://localhost:6379/0"

    ollama_base_url: str = "http://localhost:11434/v1"
    ollama_api_key: str = "ollama"
    review_model: str = "qwen2.5-coder:3b"
    embed_model: str = "nomic-embed-text"
    embed_dimensions: int = 768

    github_token: str = ""
    github_webhook_secret: str = "dev-webhook-secret"

    hitl_confidence_threshold: float = 0.75
    agent_timeout_seconds: int = 60
    max_review_cost_usd: float = 1.00
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    return Settings()
