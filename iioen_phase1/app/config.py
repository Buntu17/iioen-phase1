from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str
    redis_url: str
    master_key_b64: str
    api_key_pepper: str
    admin_token: str

    app_env: str = "local"
    request_time_drift_seconds: int = 60
    nonce_ttl_seconds: int = 120
    rate_limit_per_minute: int = 120

    class Config:
        env_file = ".env"

        
settings = Settings()
