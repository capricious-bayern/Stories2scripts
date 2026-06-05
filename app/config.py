"""Application configuration via pydantic-settings (reads .env)."""
from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # LLM (backend-only, never exposed to frontend)
    llm_api_base: str = "http://172.16.1.82:40002/v1"
    glm_api_key: str = "changeme"
    tongyi_api_key: str = "changeme"
    llm_model_name: str = "deepseek/deepseek-v4-pro"  # hardcoded per DESIGN.md
    llm_temperature: float = 0.0
    llm_timeout: int = 600

    # DB
    database_url: str = "sqlite+aiosqlite:///./novel2script.db"

    # App
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    app_debug: bool = True
    app_secret_key: str = "change-me"

    # Task system
    task_max_retries: int = 3
    task_retry_delay: int = 2
    task_poll_interval: int = 2000  # ms (hint for frontend)

    # Upload
    upload_max_size_mb: int = 10


@lru_cache
def get_settings() -> Settings:
    return Settings()
