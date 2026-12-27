import asyncio

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from db import AsyncSessionLocal

from models.restaurant import Restaurant
from models.dish import Dish
from scripts.inspect_data import (
    read_csv,
    RESTAURANTS_FILE,
    DISHES_FILE,
)
from scripts.transformers import transform_restaurant, transform_dish
from scripts.validators import validate_data

async def upsert_restaurants(
    session: AsyncSession,
    restaurants: list[dict]
) -> None:

    stmt = insert(Restaurant).values(restaurants)

    stmt = stmt.on_conflict_do_update(
        index_elements=["id"],
        set_={
            "name": stmt.excluded.name,
            "city": stmt.excluded.city,
            "cuisine": stmt.excluded.cuisine,
            "description": stmt.excluded.description,
            "lat": stmt.excluded.lat,
            "lng": stmt.excluded.lng,
            "rating": stmt.excluded.rating,
            "opening_time": stmt.excluded.opening_time,
            "closing_time": stmt.excluded.closing_time,
            "is_open": stmt.excluded.is_open,
            "price_band": stmt.excluded.price_band
        }
    )

    await session.execute(stmt)

async def upsert_dishes(
    session: AsyncSession,
    dishes: list[dict]
) -> None:
    dish_rows = [
        {**dish, "is_available": True}
        for dish in dishes
    ]
    # Keep each INSERT below PostgreSQL's bind-parameter limit. The supplied
    # dataset has 3,000 dishes and one unbatched statement exceeds that limit.
    batch_size = 500
    for offset in range(0, len(dish_rows), batch_size):
        batch = dish_rows[offset : offset + batch_size]
        stmt = insert(Dish).values(batch)
        stmt = stmt.on_conflict_do_update(
            index_elements=["id"],
            set_={
                key: getattr(stmt.excluded, key)
                for key in batch[0]
                if key != "id"
            }
        )
        await session.execute(stmt)

async def load_data(
    restaurants: list[dict],
    dishes: list[dict]
) -> None:

    async with AsyncSessionLocal() as session:

        async with session.begin():

            await upsert_restaurants(
                session,
                restaurants
            )

            await upsert_dishes(
                session,
                dishes
            )

    print("Database transaction committed")


def main() -> None:
    raw_restaurants = read_csv(RESTAURANTS_FILE)
    raw_dishes = read_csv(DISHES_FILE)

    restaurants = [
        transform_restaurant(row)
        for row in raw_restaurants
    ]
    dishes = [
        transform_dish(row)
        for row in raw_dishes
    ]

    validate_data(restaurants, dishes)
    asyncio.run(load_data(restaurants, dishes))
    print(f"Restaurants upserted: {len(restaurants)}")
    print(f"Dishes upserted: {len(dishes)}")


if __name__ == "__main__":
    main()
