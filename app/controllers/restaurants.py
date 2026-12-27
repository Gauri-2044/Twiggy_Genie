from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from controllers.base import raise_service_error
from db import get_db
from schemas.dish import DishFilter, DishResponse
from schemas.restaurant import RestaurantDetailResponse, RestaurantFilter, RestaurantResponse
from services import catalog_service
from services.errors import InvalidResourceData, ResourceNotFound


async def get_restaurants(filters: RestaurantFilter = Depends(), db: AsyncSession = Depends(get_db)) -> list[RestaurantResponse]:
    try:
        rows, _ = await catalog_service.list_restaurants(db, filters)
    except (InvalidResourceData, ResourceNotFound) as error:
        raise_service_error(error)
    return [RestaurantResponse.model_validate(row) for row in rows]


async def get_restaurant(id: str, db: AsyncSession = Depends(get_db)) -> RestaurantDetailResponse:
    try:
        row = await catalog_service.get_restaurant(db, id)
    except (InvalidResourceData, ResourceNotFound) as error:
        raise_service_error(error)
    return RestaurantDetailResponse.model_validate(row)


async def get_restaurant_menu(id: str, filters: DishFilter = Depends(), db: AsyncSession = Depends(get_db)) -> list[DishResponse]:
    try:
        rows, _ = await catalog_service.get_restaurant_menu(db, id, filters)
    except (InvalidResourceData, ResourceNotFound) as error:
        raise_service_error(error)
    return [DishResponse.model_validate(row) for row in rows]
