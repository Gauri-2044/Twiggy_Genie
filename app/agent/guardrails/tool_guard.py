from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from repositories import cart_repository, dish_repository, restaurant_repository
from services.catalog_rules import dish_is_allowed_for
from services.errors import InvalidResourceData, ResourceNotFound, ServiceConflict

ALLOWED_TOOLS = {
    "search_restaurants", "get_menu", "search_dishes", "add_to_cart", "view_cart",
    "update_cart_item", "remove_cart_item", "preview_order", "place_order", "track_order", "cancel_order",
}


def validate_arguments(schema: dict[str, Any], value: Any, path: str = "arguments") -> None:
    expected = schema.get("type")
    if expected == "object":
        if not isinstance(value, dict):
            raise InvalidResourceData(f"{path} must be an object")
        required = schema.get("required", [])
        missing = [key for key in required if key not in value]
        if missing:
            raise InvalidResourceData(f"Missing required tool arguments: {', '.join(missing)}")
        properties = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            extra = set(value) - set(properties)
            if extra:
                raise InvalidResourceData("Unexpected tool arguments were rejected")
        for key, item in value.items():
            if key in properties:
                validate_arguments(properties[key], item, f"{path}.{key}")
        return
    if expected == "array":
        if not isinstance(value, list):
            raise InvalidResourceData(f"{path} must be an array")
        if len(value) < schema.get("minItems", 0) or len(value) > schema.get("maxItems", 1000):
            raise InvalidResourceData(f"{path} item count is out of range")
        for index, item in enumerate(value):
            validate_arguments(schema.get("items", {}), item, f"{path}[{index}]")
        return
    if expected == "string" and not isinstance(value, str):
        raise InvalidResourceData(f"{path} must be a string")
    if expected == "integer" and (not isinstance(value, int) or isinstance(value, bool)):
        raise InvalidResourceData(f"{path} must be an integer")
    if expected == "number" and (not isinstance(value, int | float) or isinstance(value, bool)):
        raise InvalidResourceData(f"{path} must be a number")
    if expected == "boolean" and not isinstance(value, bool):
        raise InvalidResourceData(f"{path} must be a boolean")
    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0) or len(value) > schema.get("maxLength", 10000):
            raise InvalidResourceData(f"{path} length is out of range")
        if "enum" in schema and value not in schema["enum"]:
            raise InvalidResourceData(f"{path} is not an allowed value")
        if schema.get("format") == "uuid":
            try:
                UUID(value)
            except ValueError:
                raise InvalidResourceData(f"{path} must be a UUID") from None
    if isinstance(value, int | float) and not isinstance(value, bool):
        if value < schema.get("minimum", float("-inf")) or value > schema.get("maximum", float("inf")):
            raise InvalidResourceData(f"{path} is out of range")


def provider_tools(discovered: list[dict[str, Any]]) -> list[dict[str, Any]]:
    allowed = ALLOWED_TOOLS - {"place_order"}
    result = []
    for tool in discovered:
        name = tool.get("name")
        if name not in allowed:
            continue
        result.append({
            "type": "function",
            "function": {
                "name": name,
                "description": str(tool.get("description", ""))[:1000],
                "parameters": tool.get("input_schema", {"type": "object", "properties": {}}),
            },
        })
    return result


async def authorize_tool_call(
    db: AsyncSession,
    user_id,
    name: str,
    arguments: dict[str, Any],
    schema: dict[str, Any],
    constraints: dict[str, Any],
) -> None:
    if name not in ALLOWED_TOOLS:
        raise InvalidResourceData("That tool is not available to Genie")
    if name == "place_order":
        raise InvalidResourceData("Order placement requires explicit application confirmation")
    validate_arguments(schema, arguments)
    if name != "add_to_cart":
        return
    dish = await dish_repository.get_dish(db, arguments["dish_id"])
    if dish is None or not dish.is_available:
        raise ResourceNotFound("Dish is not available")
    if not dish_is_allowed_for(dish, constraints.get("diet", "veg"), constraints.get("allergens", [])):
        raise InvalidResourceData("That dish conflicts with the user's diet or allergen restrictions")
    restaurant = await restaurant_repository.get_restaurant(db, dish.restaurant_id)
    if restaurant is None or not restaurant.is_open:
        raise ServiceConflict("That restaurant is closed and cannot accept orders")
    cart = await cart_repository.get_cart(db, user_id)
    unit_price_rupees = dish.price / 100
    budget = constraints.get("budget")
    current_total = 0 if cart is None else sum(item.dish.price * item.quantity for item in cart.items) / 100
    if budget is not None and current_total + unit_price_rupees * arguments["quantity"] > float(budget):
        raise InvalidResourceData("That quantity exceeds the active budget")
