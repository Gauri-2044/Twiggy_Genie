from decimal import Decimal

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.dish import Dish
from models.restaurant import Restaurant
from repositories.catalog_filters import dish_diet_clause
from schemas.dish import DishFilter


async def search_dishes(
    db: AsyncSession,
    filters: DishFilter,
) -> tuple[list[Dish], int]:
    if filters.max_eta is not None:
        raise ValueError("Delivery ETA filtering is unavailable in the dish dataset")

    conditions = [Dish.is_available.is_(True)]
    if filters.city:
        conditions.append(func.lower(Restaurant.city) == filters.city.strip().lower())
    if filters.search:
        search = f"%{filters.search.strip()}%"
        conditions.append(Dish.name.ilike(search))
    if filters.diet:
        conditions.append(dish_diet_clause(filters.diet))
    if filters.exclude_allergens:
        conditions.append(
            or_(
                Dish.allergens.is_(None),
                ~Dish.allergens.overlap(
                    [
                        allergen.strip().lower()
                        for allergen in filters.exclude_allergens
                    ]
                ),
            )
        )
    if filters.spice_level is not None:
        conditions.append(Dish.spice_level == filters.spice_level)
    if filters.max_price is not None:
        conditions.append(Dish.price <= int(filters.max_price * Decimal(100)))

    statement = select(Dish).join(Restaurant, Restaurant.id == Dish.restaurant_id)
    count_statement = select(func.count()).select_from(Dish).join(
        Restaurant, Restaurant.id == Dish.restaurant_id
    )
    total = await db.scalar(count_statement.where(*conditions))
    rows = await db.scalars(
        statement
        .where(*conditions)
        .order_by(Dish.rating.desc(), Dish.id)
        .offset((filters.page - 1) * filters.limit)
        .limit(filters.limit)
    )
    return list(rows), total or 0


async def get_dish(db: AsyncSession, dish_id: str) -> Dish | None:
    return await db.get(Dish, dish_id)
