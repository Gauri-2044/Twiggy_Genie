from fastapi import Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from controllers.base import raise_service_error
from core.security import get_current_user
from db import get_db
from models.user import User
from schemas.favorite import FavoriteResponse
from services import favorite_service
from services.errors import InvalidResourceData, ResourceNotFound, ServiceConflict


async def get_favorites(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)) -> list[FavoriteResponse]:
    return [FavoriteResponse.model_validate(row) for row in await favorite_service.list_favorites(db, user.id)]


async def add_favorite(dish_id: str, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)) -> FavoriteResponse:
    try:
        row = await favorite_service.add_favorite(db, user.id, dish_id)
    except (InvalidResourceData, ResourceNotFound, ServiceConflict) as error:
        raise_service_error(error)
    return FavoriteResponse.model_validate(row)


async def remove_favorite(dish_id: str, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)) -> Response:
    try:
        await favorite_service.remove_favorite(db, user.id, dish_id)
    except (InvalidResourceData, ResourceNotFound, ServiceConflict) as error:
        raise_service_error(error)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
