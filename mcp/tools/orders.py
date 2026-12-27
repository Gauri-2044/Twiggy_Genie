from typing import Annotated
from uuid import UUID

from mcp.server.mcpserver import Context, MCPServer
from pydantic import Field

from auth import current_bearer_token
from commerce_client import CommerceClient, validate_response
from tools.schemas import (
    OrderCancellationResult,
    OrderCreate,
    OrderPreviewResponse,
    OrderResponse,
    OrderTrackingResponse,
)


def register_order_tools(server: MCPServer) -> None:
    @server.tool()
    async def preview_order(ctx: Context[CommerceClient]) -> OrderPreviewResponse:
        """Preview the authenticated user's current cart without placing an order.

        Returns the backend-issued confirmation ID and expiry. Use that ID with
        place_order before it expires; an extra approval requirement is reported
        by the Commerce API response.
        """
        commerce = ctx.request_context.lifespan_context
        response = await commerce.post(
            "/api/orders/preview",
            bearer_token=current_bearer_token(),
        )
        return validate_response(OrderPreviewResponse, response)

    @server.tool()
    async def place_order(
        confirmation_id: Annotated[
            str,
            Field(
                min_length=32,
                max_length=200,
                description="Unexpired confirmation ID returned by preview_order.",
            ),
        ],
        ctx: Context[CommerceClient],
        extra_approval: Annotated[bool, Field(description="Explicit second approval for orders above the configured threshold.")] = False,
    ) -> OrderResponse:
        """Place an order using an existing backend-issued confirmation.

        This tool never creates or refreshes confirmations. The Commerce API
        verifies ownership, expiry, reuse, and whether the cart changed.
        """
        commerce = ctx.request_context.lifespan_context
        payload = OrderCreate(confirmation_id=confirmation_id, extra_approval=extra_approval)
        response = await commerce.post(
            "/api/orders",
            json_body=payload,
            bearer_token=current_bearer_token(),
        )
        return validate_response(OrderResponse, response)

    @server.tool()
    async def track_order(
        id: Annotated[UUID, Field(description="UUID of the order to track.")],
        ctx: Context[CommerceClient],
    ) -> OrderTrackingResponse:
        """Read the authenticated user's database-backed order status and events."""
        commerce = ctx.request_context.lifespan_context
        response = await commerce.get(
            f"/api/orders/{id}/track",
            bearer_token=current_bearer_token(),
        )
        return validate_response(OrderTrackingResponse, response)

    @server.tool()
    async def cancel_order(
        id: Annotated[UUID, Field(description="UUID of the order to cancel.")],
        ctx: Context[CommerceClient],
    ) -> OrderCancellationResult:
        """Request order cancellation through the Commerce API.

        The backend applies its cancellation policy. Track the order afterward
        to read its actual status; this acknowledgment does not invent one.
        """
        commerce = ctx.request_context.lifespan_context
        await commerce.post(
            f"/api/orders/{id}/cancel",
            bearer_token=current_bearer_token(),
        )
        return OrderCancellationResult(order_id=id, request_accepted=True)
