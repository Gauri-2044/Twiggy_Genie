from uuid import UUID

from controllers.base import not_implemented


async def preview_order() -> None:
    not_implemented()


async def place_order() -> None:
    not_implemented()


async def get_orders() -> None:
    not_implemented()


async def get_order(id: UUID) -> None:
    not_implemented()


async def track_order(id: UUID) -> None:
    not_implemented()


async def cancel_order(id: UUID) -> None:
    not_implemented()
