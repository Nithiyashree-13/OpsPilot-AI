from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "OpsPilot AI"
    environment: str = "development"
    log_level: str = "INFO"
    database_url: str = "sqlite:///./data/opspilot.db"


@lru_cache
def get_settings() -> Settings:
    return Settings()