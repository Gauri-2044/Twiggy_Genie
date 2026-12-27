import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import load_dotenv


# Load local service settings when running from source. Existing process
# environment values (including Railway Variables) take precedence.
load_dotenv(Path(__file__).resolve().parent / ".env")


def _required_url(name: str, default: str) -> str:
    value = os.getenv(name, default).rstrip("/")
    parsed = urlsplit(value)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError(f"{name} must be an absolute HTTP(S) URL")
    return value


def _positive_float(name: str, default: str) -> float:
    value = float(os.getenv(name, default))
    if value <= 0:
        raise ValueError(f"{name} must be greater than zero")
    return value


def _port() -> int:
    value = int(os.getenv("PORT", os.getenv("MCP_PORT", "8001")))
    if not 1 <= value <= 65535:
        raise ValueError("MCP_PORT must be between 1 and 65535")
    return value


@dataclass(frozen=True)
class Settings:
    commerce_api_url: str
    request_timeout_seconds: float
    mcp_host: str
    mcp_port: int
    auth_issuer_url: str
    mcp_resource_url: str


settings = Settings(
    commerce_api_url=_required_url(
        "COMMERCE_API_URL",
        "http://127.0.0.1:8000",
    ),
    request_timeout_seconds=_positive_float("HTTP_TIMEOUT_SECONDS", "10"),
    mcp_host=os.getenv("MCP_HOST", "127.0.0.1"),
    mcp_port=_port(),
    auth_issuer_url=_required_url(
        "MCP_AUTH_ISSUER_URL",
        os.getenv("COMMERCE_API_URL", "http://127.0.0.1:8000"),
    ),
    mcp_resource_url=_required_url(
        "MCP_RESOURCE_URL",
        f"http://127.0.0.1:{os.getenv('MCP_PORT', '8001')}/mcp",
    ),
)
