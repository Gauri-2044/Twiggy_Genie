import json
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from agent.guardrails.output_guard import sanitize_tool_data
from agent.guardrails.tool_guard import authorize_tool_call, validate_arguments
from agent.mcp_client import TwiggyMCPClient
from services.errors import InvalidResourceData


def _filter_menu_data(value: Any, constraints: dict[str, Any]) -> Any:
    if isinstance(value, list):
        filtered = []
        for row in value:
            if not isinstance(row, dict):
                continue
            if "veg_type" in row:
                diet = constraints.get("diet", "veg")
                if diet == "jain" and not row.get("jain_friendly"):
                    continue
                types = {"veg": {"veg"}, "eggetarian": {"veg", "egg"}, "nonveg": {"nonveg"}}
                if diet in types and row.get("veg_type") not in types[diet]:
                    continue
                blocked = set(constraints.get("allergens", []))
                if blocked.intersection(item.lower() for item in (row.get("allergens") or [])):
                    continue
                budget = constraints.get("budget")
                if budget is not None and float(row.get("price", 0)) > float(budget):
                    continue
            filtered.append(_filter_menu_data(row, constraints))
        return filtered
    if isinstance(value, dict):
        return {key: _filter_menu_data(item, constraints) for key, item in value.items()}
    return sanitize_tool_data(value)


async def execute_tool(
    db: AsyncSession,
    user_id: UUID,
    client: TwiggyMCPClient,
    name: str,
    arguments: dict[str, Any],
    schema: dict[str, Any],
    constraints: dict[str, Any],
) -> tuple[dict[str, Any], Any]:
    validate_arguments(schema, arguments)
    await authorize_tool_call(db, user_id, name, arguments, schema, constraints)
    result = await client.call_tool(name, arguments)
    if result["is_error"]:
        message = "; ".join(result["content"][:2]) or "Commerce tool failed"
        return {"error": message[:500]}, None
    structured = result.get("structured")
    if structured is None:
        text = "\n".join(result.get("content", []))
        try:
            structured = json.loads(text)
        except ValueError:
            structured = text
    if name in {"get_menu", "search_restaurants"}:
        return _filter_menu_data(structured, constraints), structured
    return sanitize_tool_data(structured), structured
