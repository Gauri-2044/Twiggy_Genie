from typing import Annotated
from uuid import UUID

from mcp.server.mcpserver import Context, MCPServer
from pydantic import Field

from auth import current_bearer_token
from commerce_client import CommerceClient, validate_response
from tools.schemas import (
    CartItemCreate,
    CartItemRemovalResult,
    CartItemResponse,
    CartItemUpdate,
    CartResponse,
)


def register_cart_tools(server: MCPServer) -> None:
    @server.tool()
    async def add_to_cart(
        dish_id: Annotated[
            str,
            Field(
                min_length=1,
                max_length=20,
                description="Dish ID returned by the restaurant menu.",
            ),
        ],
        quantity: Annotated[int, Field(ge=1, le=99)],
        ctx: Context[CommerceClient],
    ) -> CartItemResponse:
        """Add a dish to the authenticated user's cart.

        The Commerce API validates dish availability and all cart business rules.
        """
        commerce = ctx.request_context.lifespan_context
        payload = CartItemCreate(dish_id=dish_id, quantity=quantity)
        response = await commerce.post(
            "/api/cart/items",
            json_body=payload,
            bearer_token=current_bearer_token(),
        )
        return validate_response(CartItemResponse, response)

    @server.tool()
    async def view_cart(ctx: Context[CommerceClient]) -> CartResponse:
        """View the authenticated user's cart, including its items and backend total."""
        commerce = ctx.request_context.lifespan_context
        response = await commerce.get(
            "/api/cart",
            bearer_token=current_bearer_token(),
        )
        return validate_response(CartResponse, response)

    @server.tool()
    async def update_cart_item(
        id: Annotated[UUID, Field(description="UUID of the cart item to update.")],
        quantity: Annotated[int, Field(ge=1, le=99)],
        ctx: Context[CommerceClient],
    ) -> CartItemResponse:
        """Set an existing cart item's quantity for the authenticated user."""
        commerce = ctx.request_context.lifespan_context
        payload = CartItemUpdate(quantity=quantity)
        response = await commerce.patch(
            f"/api/cart/items/{id}",
            json_body=payload,
            bearer_token=current_bearer_token(),
        )
        return validate_response(CartItemResponse, response)

    @server.tool()
    async def remove_cart_item(
        id: Annotated[UUID, Field(description="UUID of the cart item to remove.")],
        ctx: Context[CommerceClient],
    ) -> CartItemRemovalResult:
        """Remove an item from the authenticated user's cart."""
        commerce = ctx.request_context.lifespan_context
        await commerce.delete(
            f"/api/cart/items/{id}",
            bearer_token=current_bearer_token(),
        )
        return CartItemRemovalResult(item_id=id, removed=True)
