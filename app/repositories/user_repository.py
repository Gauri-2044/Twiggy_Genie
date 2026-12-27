from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.user import User


async def lock_user_for_update(db: AsyncSession, user_id: UUID) -> None:
    await db.scalar(
        select(User.id)
        .where(User.id == user_id)
        .with_for_update()
    )
