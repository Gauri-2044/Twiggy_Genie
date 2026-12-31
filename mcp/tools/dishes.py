from typing import Annotated, Literal

from mcp.server.mcpserver import Context, MCPServer
from pydantic import Field

from commerce_client import CommerceClient


def register_dish_tools(server: MCPServer) -> None:
    @server.tool()
    async def search_dishes(
        search: Annotated[str, Field(min_length=1, max_length=200)],
        city: Annotated[str, Field(min_length=1, max_length=100)],
        ctx: Context[CommerceClient],
        max_price: Annotated[float | None, Field(gt=0, le=100000)] = None,
        diet: Literal["veg", "jain", "eggetarian", "nonveg"] | None = None,
        exclude_allergens: Annotated[
            list[Annotated[str, Field(min_length=1, max_length=50)]],
            Field(max_length=50),
        ] | None = None,
    ) -> dict:
        """Search available dishes by name across a city, with optional price, diet, and allergen filters.

        Prefer this tool for dish-name requests such as finding pizza under a budget. Prices are in rupees.
        """
        commerce = ctx.request_context.lifespan_context
        params: dict[str, object] = {
            "search": search,
            "city": city,
            "page": 1,
            "limit": 20,
        }
        if max_price is not None:
            params["max_price"] = max_price
        if diet is not None:
            params["diet"] = diet
        if exclude_allergens:
            params["exclude_allergens"] = exclude_allergens
        return {"data": await commerce.get("/api/dishes", params=params)}
