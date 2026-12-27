from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from repositories import dish_repository, favorite_repository
from services.errors import ResourceNotFound
from services.transactions import commit_or_rollback


async def list_favorites(db: AsyncSession, user_id: UUID):
    return await favorite_repository.list_favorites(db, user_id)


async def add_favorite(db: AsyncSession, user_id: UUID, dish_id: str):
    dish = await dish_repository.get_dish(db, dish_id)
    if dish is None or not dish.is_available:
        raise ResourceNotFound("Available dish not found")
    async with commit_or_rollback(db):
        favorite = await favorite_repository.add_favorite(db, user_id, dish_id)
        favorite.dish = dish
    return favorite


async def remove_favorite(db: AsyncSession, user_id: UUID, dish_id: str) -> None:
    async with commit_or_rollback(db):
        if not await favorite_repository.remove_favorite(db, user_id, dish_id):
            raise ResourceNotFound("Favorite dish not found")
