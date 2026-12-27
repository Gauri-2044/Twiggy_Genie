import asyncio
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

from sqlalchemy import inspect

from repositories import cart_repository


def test_new_cart_marks_empty_items_as_loaded(monkeypatch) -> None:
    monkeypatch.setattr(
        cart_repository,
        "get_cart",
        AsyncMock(return_value=None),
    )
    db = Mock()
    db.flush = AsyncMock()

    cart = asyncio.run(cart_repository.get_or_create_cart(db, uuid4()))

    assert inspect(cart).attrs["items"].loaded_value == []
    db.add.assert_called_once_with(cart)
    db.flush.assert_awaited_once()
