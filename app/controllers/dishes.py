from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from controllers.base import raise_service_error
from db import get_db
from schemas.dish import DishFilter, DishResponse
from services import catalog_service
from services.errors import InvalidResourceData, ResourceNotFound


async def search_dishes(filters: DishFilter = Depends(), db: AsyncSession = Depends(get_db)) -> list[DishResponse]:
    try:
        rows, _ = await catalog_service.search_dishes(db, filters)
    except (InvalidResourceData, ResourceNotFound) as error:
        raise_service_error(error)
    return [DishResponse.model_validate(row) for row in rows]


async def get_dish(id: str, db: AsyncSession = Depends(get_db)) -> DishResponse:
    try:
        row = await catalog_service.get_dish(db, id)
    except (InvalidResourceData, ResourceNotFound) as error:
        raise_service_error(error)
    return DishResponse.model_validate(row)
