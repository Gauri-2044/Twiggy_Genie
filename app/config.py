from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    APP_NAME: str = "Twiggy Commerce API"
    APP_ENV: str = "development"

    DB_URL: str
    SUPABASE_URL: str
    SUPABASE_KEY: str
    EVAL_TOKEN_TTL_SECONDS: int = Field(default=3600, gt=0)

    DB_POOL_SIZE: int = 5
    DB_MAX_OVERFLOW: int = 5
    DB_POOL_TIMEOUT: int = 10

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )


settings = Settings()