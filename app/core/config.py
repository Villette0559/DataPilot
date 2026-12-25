from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "DataPilot"
    app_env: str = "development"
    app_version: str = "0.1.0"

    sales_admin_url: str = (
        "postgresql+psycopg://datapilot_owner:local_owner@127.0.0.1:5433/datapilot_sales"
    )
    sales_read_url: str = (
        "postgresql+psycopg://datapilot_reader:local_reader@127.0.0.1:5433/datapilot_sales"
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
