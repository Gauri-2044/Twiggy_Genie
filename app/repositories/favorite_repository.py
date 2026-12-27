from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from models.favorite import Favorite


async def list_favorites(db: AsyncSession, user_id: UUID) -> list[Favorite]:
    result = await db.scalars(
        select(Favorite)
        .options(selectinload(Favorite.dish))
        .where(Favorite.user_id == user_id)
        .order_by(Favorite.created_at.desc(), Favorite.id)
    )
    return list(result)


async def add_favorite(
    db: AsyncSession,
    user_id: UUID,
    dish_id: str,
) -> Favorite:
    favorite = await db.scalar(
        select(Favorite).where(
            Favorite.user_id == user_id,
            Favorite.dish_id == dish_id,
        )
    )
    if favorite is None:
        favorite = Favorite(user_id=user_id, dish_id=dish_id)
        db.add(favorite)
        await db.flush()
    return favorite


async def remove_favorite(
    db: AsyncSession,
    user_id: UUID,
    dish_id: str,
) -> bool:
    favorite = await db.scalar(
        select(Favorite).where(
            Favorite.user_id == user_id,
            Favorite.dish_id == dish_id,
        )
    )
    if favorite is None:
        return False
    await db.delete(favorite)
    await db.flush()
    return True
