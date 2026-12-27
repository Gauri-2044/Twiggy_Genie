from controllers.base import not_implemented


async def get_restaurants(
    search: str | None = None,
    city: str | None = None,
    cuisine: str | None = None,
    diet: str | None = None,
    max_price: int | None = None,
    min_rating: float | None = None,
    max_eta: int | None = None,
    sort_by: str | None = None,
    sort_order: str | None = None,
    page: int = 1,
    limit: int = 20,
) -> None:
    not_implemented()


async def get_restaurant(id: str) -> None:
    not_implemented()


async def get_restaurant_menu(id: str) -> None:
    not_implemented()
