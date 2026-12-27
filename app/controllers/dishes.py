from fastapi import Query

from controllers.base import not_implemented


async def search_dishes(
    search: str | None = None,
    diet: str | None = None,
    exclude_allergens: list[str] | None = Query(default=None),
    spice_level: str | None = None,
    max_price: int | None = None,
    max_eta: int | None = None,
) -> None:
    not_implemented()


async def get_dish(id: str) -> None:
    not_implemented()
