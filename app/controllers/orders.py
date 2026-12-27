from uuid import UUID

from fastapi import Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from controllers.base import raise_service_error
from core.security import get_current_user
from db import get_db
from models.user import User
from schemas.order import OrderCreate, OrderPreviewResponse, OrderResponse, OrderTrackingResponse
from services import order_service
from services.errors import InvalidResourceData, ResourceNotFound, ServiceConflict


async def preview_order(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)) -> OrderPreviewResponse:
    try:
        token, confirmation = await order_service.preview_order(db, user.id)
    except (InvalidResourceData, ResourceNotFound, ServiceConflict) as error:
        raise_service_error(error)
    return OrderPreviewResponse(
        confirmation_id=token, expires_at=confirmation.expires_at,
        total=confirmation.total / 100,
        requires_extra_approval=confirmation.requires_extra_approval,
    )


async def place_order(payload: OrderCreate, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)) -> OrderResponse:
    try:
        row = await order_service.place_order(db, user.id, payload)
    except (InvalidResourceData, ResourceNotFound, ServiceConflict) as error:
        raise_service_error(error)
    return OrderResponse.model_validate(row)


async def get_orders(page: int = Query(1, ge=1), limit: int = Query(20, ge=1, le=100), db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)) -> list[OrderResponse]:
    rows = await order_service.list_orders(db, user.id, page=page, limit=limit)
    return [OrderResponse.model_validate(row) for row in rows]


async def get_order(id: UUID, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)) -> OrderResponse:
    try:
        row = await order_service.get_order(db, user.id, id)
    except (InvalidResourceData, ResourceNotFound, ServiceConflict) as error:
        raise_service_error(error)
    return OrderResponse.model_validate(row)


async def track_order(id: UUID, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)) -> OrderTrackingResponse:
    try:
        row = await order_service.track_order(db, user.id, id)
    except (InvalidResourceData, ResourceNotFound, ServiceConflict) as error:
        raise_service_error(error)
    return OrderTrackingResponse.model_validate(row)


async def cancel_order(id: UUID, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)) -> dict[str, object]:
    try:
        row = await order_service.cancel_order(db, user.id, id)
    except (InvalidResourceData, ResourceNotFound, ServiceConflict) as error:
        raise_service_error(error)
    return {"order_id": row.id, "request_accepted": row.status == "CANCELLED"}
