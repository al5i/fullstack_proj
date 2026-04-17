from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "VK Community Insights Dashboard API"
    api_prefix: str = ""
    vk_service_token: str = Field(default="test_service_token_replace_me", alias="VK_SERVICE_TOKEN")
    vk_api_version: str = Field(default="5.199", alias="VK_API_VERSION")
    cache_ttl_seconds: int = Field(default=1200, alias="CACHE_TTL_SECONDS")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    backend_cors_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:5173", "http://127.0.0.1:5173"],
        alias="BACKEND_CORS_ORIGINS",
    )
    max_range_days: int = 93
    vk_api_timeout_seconds: float = 20.0
    vk_placeholder_token: str = "test_service_token_replace_me"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        populate_by_name=True,
    )

    @field_validator("backend_cors_origins", mode="before")
    @classmethod
    def split_origins(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, list):
            return value
        return [item.strip() for item in value.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
