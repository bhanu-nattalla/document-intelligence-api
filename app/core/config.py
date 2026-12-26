from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application settings, read from environment variables and .env."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    openai_api_key: SecretStr | None = None
    openai_model: str = ""
    tesseract_cmd: str | None = None
    openai_timeout_seconds: float = Field(default=60, gt=0)
    database_url: str = "sqlite:///./documents.db"
    max_retries: int = Field(default=3, ge=0, le=10)
    max_file_size_mb: int = Field(default=10, gt=0)


@lru_cache
def get_settings() -> Settings:
    return Settings()
