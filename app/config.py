from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    APP_NAME: str = "Twiggy Commerce API"
    APP_ENV: str = "development"
    CORS_ALLOWED_ORIGINS: str = ""

    DB_URL: str
    SUPABASE_URL: str
    SUPABASE_KEY: str
    EVAL_TOKEN_TTL_SECONDS: int = Field(default=3600, gt=0)

    AGENT_LLM_BASE_URL: str = "https://api.openai.com/v1"
    AGENT_LLM_API_KEY: str | None = None
    AGENT_LLM_MODEL: str = "gpt-4.1-mini"
    AGENT_LLM_TIMEOUT_SECONDS: float = Field(default=30, gt=0, le=120)
    AGENT_MAX_TOOL_CALLS: int = Field(default=6, ge=1, le=20)
    AGENT_MCP_SERVER_URL: str = "http://127.0.0.1:8001/mcp"
    AGENT_INPUT_COST_PER_1M_USD: float | None = Field(default=None, ge=0)
    AGENT_OUTPUT_COST_PER_1M_USD: float | None = Field(default=None, ge=0)

    DB_POOL_SIZE: int = 5
    DB_MAX_OVERFLOW: int = 5
    DB_POOL_TIMEOUT: int = 10

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )


settings = Settings()
