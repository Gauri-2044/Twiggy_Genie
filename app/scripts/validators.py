def validate_restaurant(row: dict) -> None:

    restaurant_id = row["id"]

    if not restaurant_id.strip():
        raise ValueError("Restaurant ID is missing")

    if not row["name"].strip():
        raise ValueError(
            f"{restaurant_id}: Name is missing"
        )

    if not row["city"].strip():
        raise ValueError(
            f"{restaurant_id}: City is missing"
        )

    if not row["cuisine"].strip():
        raise ValueError(
            f"{restaurant_id}: Cuisine is missing"
        )

    if not 0 <= row["rating"] <= 5:
        raise ValueError(
            f"{restaurant_id}: Invalid rating"
        )

    if not -90 <= row["lat"] <= 90:
        raise ValueError(
            f"{restaurant_id}: Invalid latitude"
        )

    if not -180 <= row["lng"] <= 180:
        raise ValueError(
            f"{restaurant_id}: Invalid longitude"
        )

    if not isinstance(row["is_open"], bool):
        raise ValueError(
            f"{restaurant_id}: Invalid is_open"
        )

ALLOWED_VEG_TYPES = {
    "veg",
    "nonveg",
    "egg"
}


def validate_dish(row: dict) -> None:

    dish_id = row["id"]

    if not dish_id.strip():
        raise ValueError("Dish ID is missing")

    if not row["restaurant_id"].strip():
        raise ValueError(
            f"{dish_id}: Restaurant ID is missing"
        )

    if not row["name"].strip():
        raise ValueError(
            f"{dish_id}: Dish name is missing"
        )

    if row["veg_type"] not in ALLOWED_VEG_TYPES:
        raise ValueError(
            f"{dish_id}: Invalid veg_type"
        )

    if row["price"] < 0:
        raise ValueError(
            f"{dish_id}: Invalid price"
        )

    if not 0 <= row["rating"] <= 5:
        raise ValueError(
            f"{dish_id}: Invalid rating"
        )

    if row["prep_minutes"] <= 0:
        raise ValueError(
            f"{dish_id}: Invalid preparation time"
        )

    if not isinstance(row["jain_friendly"], bool):
        raise ValueError(
            f"{dish_id}: Invalid jain_friendly"
        )

validators = {
    "restaurant": validate_restaurant,
    "dish": validate_dish
}


def validate_data(restaurants: list[dict], dishes: list[dict]) -> None:
    for restaurant in restaurants:
        validate_restaurant(restaurant)

    for dish in dishes:
        validate_dish(dish)
