import asyncio
from uuid import uuid4

import httpx
import pytest
from mcp.server.auth.provider import AccessToken
from mcp.server.mcpserver import MCPServer
from pydantic import ValidationError
from starlette.exceptions import HTTPException

from auth import CommerceClientHolder, CommerceTokenVerifier
from commerce_client import CommerceAPIError, CommerceClient
from tools.cart import register_cart_tools
from tools.orders import register_order_tools
from tools.schemas import CartItemCreate, CartItemUpdate, OrderCreate
from config import _port


def test_commerce_client_reuses_client_and_scopes_request_headers() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(204, request=request)

    async def exercise() -> None:
        async with httpx.AsyncClient(
            base_url="http://commerce.test",
            transport=httpx.MockTransport(handler),
        ) as shared_client:
            commerce = CommerceClient(shared_client)
            result = await commerce.get(
                "/api/cart",
                params={"page": 2},
                bearer_token="first-token",
            )
            assert result is None

            result = await commerce.patch(
                "/api/cart/items/123",
                json_body=CartItemUpdate(quantity=3),
                timeout=0.25,
            )
            assert result is None

            await commerce.delete("/api/cart/items/123")

    asyncio.run(exercise())

    assert requests[0].url.params["page"] == "2"
    assert requests[0].headers["Authorization"] == "Bearer first-token"
    assert "Authorization" not in requests[1].headers
    assert requests[1].read() == b'{"quantity":3}'
    assert requests[1].extensions["timeout"]["read"] == 0.25
    assert "Authorization" not in requests[2].headers


def test_commerce_client_maps_http_errors_without_returning_backend_body() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            422,
            json={"detail": "private backend diagnostic"},
            request=request,
        )

    async def exercise() -> None:
        async with httpx.AsyncClient(
            base_url="http://commerce.test",
            transport=httpx.MockTransport(handler),
        ) as client:
            with pytest.raises(CommerceAPIError) as exc_info:
                await CommerceClient(client).post("/api/orders")

        assert exc_info.value.status_code == 422
        assert "private backend diagnostic" not in str(exc_info.value)

    asyncio.run(exercise())


def test_commerce_client_surfaces_timeout_safely() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("sensitive transport detail", request=request)

    async def exercise() -> None:
        async with httpx.AsyncClient(
            base_url="http://commerce.test",
            transport=httpx.MockTransport(handler),
        ) as client:
            with pytest.raises(CommerceAPIError) as exc_info:
                await CommerceClient(client).get("/api/cart")

        assert exc_info.value.code == "timeout"
        assert "sensitive transport detail" not in str(exc_info.value)

    asyncio.run(exercise())


def test_backend_verifier_accepts_eval_tokens_and_rejects_invalid_tokens() -> None:
    user_id = uuid4()
    verified_headers: list[str | None] = []

    def handler(request: httpx.Request) -> httpx.Response:
        authorization = request.headers.get("Authorization")
        verified_headers.append(authorization)
        if authorization == "Bearer invalid":
            return httpx.Response(401, request=request)
        return httpx.Response(
            200,
            json={
                "id": str(user_id),
                "email": "not-forwarded@example.test",
                "auth_provider": "evaluation",
            },
            request=request,
        )

    async def exercise() -> tuple[AccessToken | None, AccessToken | None]:
        async with httpx.AsyncClient(
            base_url="http://commerce.test",
            transport=httpx.MockTransport(handler),
        ) as client:
            holder = CommerceClientHolder()
            holder.install(CommerceClient(client))
            verifier = CommerceTokenVerifier(holder)
            valid = await verifier.verify_token("eval-valid-token")
            invalid = await verifier.verify_token("invalid")
            return valid, invalid

    valid, invalid = asyncio.run(exercise())

    assert valid is not None
    assert valid.subject == str(user_id)
    assert valid.claims == {"auth_provider": "evaluation"}
    assert "email" not in (valid.claims or {})
    assert invalid is None
    assert verified_headers == [
        "Bearer eval-valid-token",
        "Bearer invalid",
    ]


def test_backend_verifier_surfaces_auth_service_unavailability() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, request=request)

    async def exercise() -> None:
        async with httpx.AsyncClient(
            base_url="http://commerce.test",
            transport=httpx.MockTransport(handler),
        ) as client:
            holder = CommerceClientHolder()
            holder.install(CommerceClient(client))
            verifier = CommerceTokenVerifier(holder)
            with pytest.raises(HTTPException) as exc_info:
                await verifier.verify_token("eval-valid-token")

        assert exc_info.value.status_code == 503
        assert "eval-valid-token" not in str(exc_info.value)

    asyncio.run(exercise())


def test_tool_registration_exposes_required_names_and_typed_schemas() -> None:
    server = MCPServer(name="test")
    register_cart_tools(server)
    register_order_tools(server)
    tools = asyncio.run(server.list_tools())
    by_name = {tool.name: tool for tool in tools}

    expected_names = {
        "add_to_cart",
        "view_cart",
        "update_cart_item",
        "remove_cart_item",
        "preview_order",
        "place_order",
        "track_order",
        "cancel_order",
    }
    assert expected_names <= by_name.keys()
    assert all(by_name[name].output_schema is not None for name in expected_names)
    assert by_name["add_to_cart"].input_schema["properties"]["quantity"] == {
        "maximum": 99,
        "minimum": 1,
        "type": "integer",
    }
    assert by_name["place_order"].input_schema["properties"]["confirmation_id"][
        "minLength"
    ] == 32


def test_tool_request_contracts_reject_invalid_quantities_and_confirmations() -> None:
    with pytest.raises(ValidationError):
        CartItemCreate(dish_id="dish-1", quantity=0)
    with pytest.raises(ValidationError):
        CartItemUpdate(quantity=100)
    with pytest.raises(ValidationError):
        OrderCreate(confirmation_id="too-short")


def test_railway_port_overrides_local_mcp_port(monkeypatch) -> None:
    monkeypatch.setenv("PORT", "9123")
    monkeypatch.setenv("MCP_PORT", "8001")
    assert _port() == 9123
