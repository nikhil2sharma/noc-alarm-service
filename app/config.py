"""Settings from environment variables (12-factor). See .env.example."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "NOC Alarm Service"
    database_url: str = "sqlite:///./noc.db"          # docker-compose sets Postgres
    secret_key: str = "change-me-in-env"             # MUST be overridden outside dev
    access_token_minutes: int = 15
    jwt_algorithm: str = "HS256"
    max_page_size: int = 200


@lru_cache
def get_settings() -> Settings:
    return Settings()
