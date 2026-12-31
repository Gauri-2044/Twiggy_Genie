from typing import Any

import httpx2
from mcp import Client

from config import settings


class BearerAuth(httpx2.Auth):
    def __init__(self, token: str) -> None:
        self.token = token

    async def async_auth_flow(self, request):
        request.headers["Authorization"] = f"Bearer {self.token}"
        yield request


class TwiggyMCPClient:
    """One authenticated SDK session, created and closed for each agent request."""

    def __init__(self, bearer_token: str) -> None:
        self.bearer_token = bearer_token
        self.client: Client | None = None

    async def __aenter__(self) -> "TwiggyMCPClient":
        self.client = Client(
            settings.AGENT_MCP_SERVER_URL,
            auth=BearerAuth(self.bearer_token),
            # The MCP session stays open while the LLM is thinking. Keep its
            # read timeout above the provider timeout or the idle SSE stream
            # can expire before the agent makes its next tool call.
            read_timeout_seconds=max(60, settings.AGENT_LLM_TIMEOUT_SECONDS + 30),
        )
        await self.client.__aenter__()
        return self

    async def __aexit__(self, exc_type, exc, traceback) -> None:
        if self.client is not None:
            await self.client.__aexit__(exc_type, exc, traceback)
            self.client = None

    def _ready(self) -> Client:
        if self.client is None:
            raise RuntimeError("MCP client is not connected")
        return self.client

    async def list_tools(self) -> list[dict[str, Any]]:
        result = await self._ready().list_tools()
        return [
            {
                "name": tool.name,
                "description": tool.description or "",
                "input_schema": getattr(tool, "input_schema", getattr(tool, "inputSchema", {})),
            }
            for tool in result.tools
        ]

    async def call_tool(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        result = await self._ready().call_tool(tool_name, arguments)
        structured = getattr(result, "structured_content", None)
        if structured is None:
            structured = getattr(result, "structuredContent", None)
        content = []
        for block in getattr(result, "content", []) or []:
            text = getattr(block, "text", None)
            if text is not None:
                content.append(text)
        return {
            "is_error": bool(getattr(result, "is_error", getattr(result, "isError", False))),
            "structured": structured,
            "content": content,
        }
