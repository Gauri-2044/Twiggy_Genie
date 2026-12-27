from sqlalchemy.ext.asyncio import AsyncSession

from repositories import restaurant_repository, dish_repository
from schemas.dish import DishFilter
from schemas.restaurant import RestaurantFilter
from services.errors import InvalidResourceData, ResourceNotFound


async def list_restaurants(db: AsyncSession, filters: RestaurantFilter):
    try:
        return await restaurant_repository.list_restaurants(db, filters)
    except ValueError as error:
        raise InvalidResourceData(str(error)) from error


async def get_restaurant(db: AsyncSession, restaurant_id: str):
    restaurant = await restaurant_repository.get_restaurant(db, restaurant_id)
    if restaurant is None:
        raise ResourceNotFound("Restaurant not found")
    return restaurant


async def get_restaurant_menu(db: AsyncSession, restaurant_id: str, filters: DishFilter):
    await get_restaurant(db, restaurant_id)
    try:
        return await restaurant_repository.get_restaurant_menu(db, restaurant_id, filters)
    except ValueError as error:
        raise InvalidResourceData(str(error)) from error


async def search_dishes(db: AsyncSession, filters: DishFilter):
    try:
        return await dish_repository.search_dishes(db, filters)
    except ValueError as error:
        raise InvalidResourceData(str(error)) from error


async def get_dish(db: AsyncSession, dish_id: str):
    dish = await dish_repository.get_dish(db, dish_id)
    if dish is None or not dish.is_available:
        raise ResourceNotFound("Dish not found")
    return dish
