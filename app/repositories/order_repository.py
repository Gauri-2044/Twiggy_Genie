from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from models.order import Order, OrderStatusHistory


async def list_orders(
    db: AsyncSession,
    user_id: UUID,
    *,
    offset: int = 0,
    limit: int = 20,
) -> list[Order]:
    result = await db.scalars(
        select(Order)
        .options(selectinload(Order.items))
        .where(Order.user_id == user_id)
        .order_by(Order.created_at.desc(), Order.id)
        .offset(offset)
        .limit(limit)
    )
    return list(result)


async def get_order(
    db: AsyncSession,
    user_id: UUID,
    order_id: UUID,
) -> Order | None:
    return await db.scalar(
        select(Order)
        .options(selectinload(Order.items), selectinload(Order.events))
        .where(Order.user_id == user_id, Order.id == order_id)
    )


async def create_order(db: AsyncSession, order: Order) -> Order:
    db.add(order)
    await db.flush()
    return order


async def add_status_event(
    db: AsyncSession,
    order_id: UUID,
    status: str,
) -> OrderStatusHistory:
    event = OrderStatusHistory(order_id=order_id, status=status)
    db.add(event)
    await db.flush()
    return event
