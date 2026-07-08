from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    app_name: str = "Clash Clan Monitor API"
    database_url: str = Field(
        default="postgresql+psycopg://postgres:postgres@localhost:5432/clash_clan_monitor",
        validation_alias="DATABASE_URL",
    )
    clash_royale_api_base_url: str = Field(
        default="https://api.clashroyale.com/v1",
        validation_alias="CLASH_ROYALE_API_BASE_URL",
    )
    clash_royale_api_token: str | None = Field(
        default=None,
        validation_alias="CLASH_ROYALE_API_TOKEN",
    )
    default_clan_tag: str | None = Field(default=None, validation_alias="DEFAULT_CLAN_TAG")


@lru_cache
def get_settings() -> Settings:
    return Settings()
