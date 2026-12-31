from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    APP_NAME: str = "Twiggy Commerce API"
    APP_ENV: str = "development"
    CORS_ALLOWED_ORIGINS: str = ""

    DB_URL: str
    SUPABASE_URL: str
    SUPABASE_KEY: str
    EVAL_TOKEN_TTL_SECONDS: int = Field(default=3600, gt=0)

    AGENT_LLM_BASE_URL: str = "https://generativelanguage.googleapis.com/v1beta/openai"
    AGENT_LLM_API_KEY: str | None = Field(
        default=None,
        validation_alias=AliasChoices("AGENT_LLM_API_KEY", "GEMINI_API_KEY"),
    )
    AGENT_LLM_MODEL: str = Field(
        default="gemini-3.5-flash-lite",
        validation_alias=AliasChoices("AGENT_LLM_MODEL", "LLM_MODEL"),
    )
    AGENT_LLM_TEMPERATURE: float = Field(
        default=0.2,
        ge=0,
        le=2,
        validation_alias=AliasChoices("AGENT_LLM_TEMPERATURE", "LLM_TEMPERATURE"),
    )
    AGENT_SYSTEM_PROMPT: str | None = Field(
        default=None,
        validation_alias=AliasChoices("AGENT_SYSTEM_PROMPT", "SYSTEM_PROMPT"),
    )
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
