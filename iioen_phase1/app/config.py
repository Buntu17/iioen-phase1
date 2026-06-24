from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = Field(alias="DATABASE_URL")
    master_key_b64: str = Field(alias="MASTER_KEY_B64")
    api_key_pepper: str = Field(alias="API_KEY_PEPPER")
    admin_token: str = Field(alias="ADMIN_TOKEN")

    app_name: str = "IIOEN Phase 1 API"
    environment: str = "development"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()