import asyncio
import socket
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import uuid4

import httpx
import httpx2
import uvicorn
from mcp import Client
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver import MCPServer

from auth import CommerceClientHolder, CommerceTokenVerifier
from commerce_client import CommerceClient
from tools.cart import register_cart_tools


class BearerAuth(httpx2.Auth):
    def __init__(self, token: str) -> None:
        self.token = token

    async def async_auth_flow(self, request):
        request.headers["Authorization"] = f"Bearer {self.token}"
        yield request


def test_python_mcp_client_calls_authenticated_streamable_http_tool() -> None:
    token = "eval-streamable-token"
    user_id = uuid4()
    cart_id = uuid4()
    api_requests: list[tuple[str, str | None]] = []

    def backend_handler(request: httpx.Request) -> httpx.Response:
        authorization = request.headers.get("Authorization")
        api_requests.append((request.url.path, authorization))
        if authorization != f"Bearer {token}":
            return httpx.Response(401, request=request)
        if request.url.path == "/api/auth/me":
            return httpx.Response(
                200,
                json={
                    "id": str(user_id),
                    "email": "streamable@example.test",
                    "auth_provider": "evaluation",
                },
                request=request,
            )
        if request.url.path == "/api/cart":
            return httpx.Response(
                200,
                json={
                    "id": str(cart_id),
                    "restaurant_id": None,
                    "items": [],
                    "total": 0,
                },
                request=request,
            )
        return httpx.Response(404, request=request)

    clients = CommerceClientHolder()

    @asynccontextmanager
    async def lifespan(_: MCPServer) -> AsyncIterator[CommerceClient]:
        async with httpx.AsyncClient(
            base_url="http://commerce.test",
            transport=httpx.MockTransport(backend_handler),
        ) as backend:
            commerce = CommerceClient(backend)
            clients.install(commerce)
            try:
                yield commerce
            finally:
                clients.clear()

    server = MCPServer(
        name="test",
        lifespan=lifespan,
        auth=AuthSettings(
            issuer_url="https://issuer.test",
            resource_server_url=None,
            required_scopes=["commerce"],
        ),
        token_verifier=CommerceTokenVerifier(clients),
    )
    register_cart_tools(server)
    app = server.streamable_http_app()

    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen()
    port = listener.getsockname()[1]
    uvicorn_server = uvicorn.Server(
        uvicorn.Config(app, host="127.0.0.1", port=port, log_level="critical")
    )

    async def exercise() -> None:
        server_task = asyncio.create_task(uvicorn_server.serve(sockets=[listener]))
        try:
            for _ in range(100):
                if uvicorn_server.started:
                    break
                if server_task.done():
                    await server_task
                await asyncio.sleep(0.01)
            assert uvicorn_server.started

            url = f"http://127.0.0.1:{port}/mcp"
            async with httpx2.AsyncClient() as anonymous_client:
                anonymous_response = await anonymous_client.get(url)
            assert anonymous_response.status_code == 401

            async with httpx2.AsyncClient(auth=BearerAuth("invalid")) as invalid_client:
                invalid_response = await invalid_client.get(url)
            assert invalid_response.status_code == 401

            async with Client(url, auth=BearerAuth(token)) as client:
                discovered = await client.list_tools()
                assert "view_cart" in {tool.name for tool in discovered.tools}
                result = await client.call_tool("view_cart", {})

            assert result.is_error is False
            assert result.structured_content["id"] == str(cart_id)
            assert result.structured_content["items"] == []
            assert ("/api/cart", f"Bearer {token}") in api_requests
            assert ("/api/cart", "Bearer invalid") not in api_requests
        finally:
            uvicorn_server.should_exit = True
            await server_task

    asyncio.run(exercise())
