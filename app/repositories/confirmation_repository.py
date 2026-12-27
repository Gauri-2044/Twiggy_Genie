from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from models.confirmation import OrderConfirmation


async def create_confirmation(
    db: AsyncSession,
    confirmation: OrderConfirmation,
) -> OrderConfirmation:
    db.add(confirmation)
    await db.flush()
    return confirmation


async def get_confirmation(
    db: AsyncSession,
    user_id: UUID,
    token_hash: str,
) -> OrderConfirmation | None:
    return await db.scalar(
        select(OrderConfirmation).where(
            OrderConfirmation.user_id == user_id,
            OrderConfirmation.token_hash == token_hash,
            OrderConfirmation.used_at.is_(None),
            OrderConfirmation.expires_at > datetime.now(timezone.utc),
        )
    )


async def consume_confirmation(
    db: AsyncSession,
    *,
    user_id: UUID,
    cart_id: UUID,
    cart_version: int,
    token_hash: str,
) -> OrderConfirmation | None:
    statement = (
        update(OrderConfirmation)
        .where(
            OrderConfirmation.user_id == user_id,
            OrderConfirmation.cart_id == cart_id,
            OrderConfirmation.cart_version == cart_version,
            OrderConfirmation.token_hash == token_hash,
            OrderConfirmation.used_at.is_(None),
            OrderConfirmation.expires_at > datetime.now(timezone.utc),
        )
        .values(used_at=datetime.now(timezone.utc))
        .returning(OrderConfirmation)
    )
    return await db.scalar(statement)
