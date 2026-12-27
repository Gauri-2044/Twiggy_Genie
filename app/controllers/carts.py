from uuid import UUID

from controllers.base import not_implemented


async def get_cart() -> None:
    not_implemented()


async def add_cart_item() -> None:
    not_implemented()


async def update_cart_item(id: UUID) -> None:
    not_implemented()


async def remove_cart_item(id: UUID) -> None:
    not_implemented()


async def clear_cart() -> None:
    not_implemented()
