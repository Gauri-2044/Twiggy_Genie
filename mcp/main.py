from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver import MCPServer

from auth import CommerceClientHolder, CommerceTokenVerifier
from commerce_client import CommerceClient
from config import settings
from tools.cart import register_cart_tools
from tools.dishes import register_dish_tools
from tools.orders import register_order_tools
from tools.restaurants import register_restaurant_tools

clients = CommerceClientHolder()


@asynccontextmanager
async def lifespan(_: MCPServer) -> AsyncIterator[CommerceClient]:
    async with httpx.AsyncClient(
        base_url=settings.commerce_api_url,
        timeout=settings.request_timeout_seconds,
    ) as client:
        commerce = CommerceClient(client)
        clients.install(commerce)
        try:
            yield commerce
        finally:
            clients.clear()


server = MCPServer(
    name="Twiggy MCP Server",
    lifespan=lifespan,
    auth=AuthSettings(
        issuer_url=settings.auth_issuer_url,
        resource_server_url=settings.mcp_resource_url,
        required_scopes=["commerce"],
        scopes_supported=["commerce"],
        validate_token_resource=False,
    ),
    token_verifier=CommerceTokenVerifier(clients),
)

register_restaurant_tools(server)
register_dish_tools(server)
register_cart_tools(server)
register_order_tools(server)


@server.tool()
def greet(name: str) -> str:
    """Welcome a user to Twiggy."""
    return f"Welcome to Twiggy, {name}!"


if __name__ == "__main__":
    server.run(
        transport="streamable-http",
        host=settings.mcp_host,
        port=settings.mcp_port,
    )
