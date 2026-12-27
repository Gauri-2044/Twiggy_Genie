from uuid import UUID

from fastapi import Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from controllers.base import raise_service_error
from core.security import get_current_user
from db import get_db
from models.user import User
from schemas.cart import CartItemCreate, CartItemResponse, CartItemUpdate, CartResponse
from services import cart_service
from services.errors import InvalidResourceData, ResourceNotFound, ServiceConflict


def _response(cart) -> CartResponse:
    return CartResponse.model_validate({
        "id": cart.id, "restaurant_id": cart.restaurant_id,
        "items": cart.items, "total": cart_service.cart_total(cart) / 100,
    })


async def get_cart(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)) -> CartResponse:
    return _response(await cart_service.get_cart(db, user.id))


async def add_cart_item(payload: CartItemCreate, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)) -> CartItemResponse:
    try:
        item = await cart_service.add_item(db, user.id, payload)
    except (InvalidResourceData, ResourceNotFound, ServiceConflict) as error:
        raise_service_error(error)
    return CartItemResponse.model_validate(item)


async def update_cart_item(id: UUID, payload: CartItemUpdate, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)) -> CartItemResponse:
    try:
        item = await cart_service.update_item(db, user.id, id, payload)
    except (InvalidResourceData, ResourceNotFound, ServiceConflict) as error:
        raise_service_error(error)
    return CartItemResponse.model_validate(item)


async def remove_cart_item(id: UUID, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)) -> Response:
    try:
        await cart_service.remove_item(db, user.id, id)
    except (InvalidResourceData, ResourceNotFound, ServiceConflict) as error:
        raise_service_error(error)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


async def clear_cart(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)) -> Response:
    await cart_service.clear_cart(db, user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
