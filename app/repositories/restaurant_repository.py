from decimal import Decimal

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.dish import Dish
from models.restaurant import Restaurant
from repositories.catalog_filters import dish_diet_clause
from schemas.dish import DishFilter
from schemas.restaurant import RestaurantFilter


async def list_restaurants(
    db: AsyncSession,
    filters: RestaurantFilter,
) -> tuple[list[Restaurant], int]:
    if filters.max_eta is not None:
        raise ValueError("Delivery ETA filtering is unavailable in the restaurant dataset")

    conditions = []
    if filters.search:
        search = f"%{filters.search.strip()}%"
        conditions.append(
            or_(
                Restaurant.name.ilike(search),
                Restaurant.cuisine.ilike(search),
                Restaurant.description.ilike(search),
            )
        )
    if filters.city:
        conditions.append(Restaurant.city.ilike(filters.city.strip()))
    if filters.cuisine:
        conditions.append(Restaurant.cuisine.ilike(f"%{filters.cuisine.strip()}%"))
    if filters.min_rating is not None:
        conditions.append(Restaurant.rating >= filters.min_rating)

    dish_conditions = []
    if filters.diet:
        dish_conditions.append(dish_diet_clause(filters.diet))
    if filters.max_price is not None:
        max_price_paise = int(filters.max_price * Decimal(100))
        dish_conditions.append(Dish.price <= max_price_paise)
    if dish_conditions:
        conditions.append(
            select(Dish.id)
            .where(Dish.restaurant_id == Restaurant.id, *dish_conditions)
            .exists()
        )

    sort_columns = {
        "name": Restaurant.name,
        "rating": Restaurant.rating,
        "price_band": Restaurant.price_band,
        "city": Restaurant.city,
    }
    sort_column = sort_columns[filters.sort_by]
    ordering = sort_column.desc() if filters.sort_order == "desc" else sort_column.asc()

    total = await db.scalar(
        select(func.count()).select_from(Restaurant).where(*conditions)
    )
    rows = await db.scalars(
        select(Restaurant)
        .where(*conditions)
        .order_by(ordering, Restaurant.id)
        .offset((filters.page - 1) * filters.limit)
        .limit(filters.limit)
    )
    return list(rows), total or 0


async def get_restaurant(
    db: AsyncSession,
    restaurant_id: str,
) -> Restaurant | None:
    return await db.get(Restaurant, restaurant_id)


async def get_restaurant_menu(
    db: AsyncSession,
    restaurant_id: str,
    filters: DishFilter,
) -> tuple[list[Dish], int]:
    if filters.max_eta is not None:
        raise ValueError("Delivery ETA filtering is unavailable in the restaurant dataset")

    conditions = [Dish.restaurant_id == restaurant_id, Dish.is_available.is_(True)]
    if filters.search:
        conditions.append(Dish.name.ilike(f"%{filters.search.strip()}%"))
    if filters.diet:
        conditions.append(dish_diet_clause(filters.diet))
    if filters.exclude_allergens:
        conditions.append(
            or_(
                Dish.allergens.is_(None),
                ~Dish.allergens.overlap(
                    [item.strip().lower() for item in filters.exclude_allergens]
                ),
            )
        )
    if filters.spice_level is not None:
        conditions.append(Dish.spice_level == filters.spice_level)
    if filters.max_price is not None:
        conditions.append(Dish.price <= int(filters.max_price * Decimal(100)))

    total = await db.scalar(select(func.count()).select_from(Dish).where(*conditions))
    rows = await db.scalars(
        select(Dish)
        .where(*conditions)
        .order_by(Dish.name, Dish.id)
        .offset((filters.page - 1) * filters.limit)
        .limit(filters.limit)
    )
    return list(rows), total or 0
