from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str
    redis_url: str

    master_key_b64: str
    api_key_pepper: str
    admin_token: str

    app_env: str = "development"

    request_time_drift_seconds: int = 300
    nonce_ttl_seconds: int = 600
    rate_limit_per_minute: int = 60

    rapidapi_require_proxy_secret: bool = False
    rapidapi_proxy_secret: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )


settings = Settings()
