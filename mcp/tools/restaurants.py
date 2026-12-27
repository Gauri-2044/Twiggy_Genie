from mcp.server.mcpserver import MCPServer, Context
from commerce_client import CommerceClient


def register_restaurant_tools(server: MCPServer):

    @server.tool()
    async def search_restaurants(
        city: str,
        ctx: Context[CommerceClient]
    ) -> dict:
        """Search restaurants in a city."""

        commerce = ctx.request_context.lifespan_context

        return {
            "data": await commerce.get(
                "/api/restaurants",
                params={"city": city}
            )
        }

    @server.tool()
    async def get_menu(
        restaurant_id: str,
        ctx: Context[CommerceClient]
    ) -> dict:

        """Get the menu and available dishes of a specific restaurant."""

        commerce = ctx.request_context.lifespan_context

        data = await commerce.get(
            f"/api/restaurants/{restaurant_id}/menu"
        )

        return {"data": data}