#Transform data
from scripts.inspect_data import parse_bool, parse_open_hours
from scripts.inspect_data import parse_allergens, parse_price

def transform_restaurant(row: dict) -> dict:
    opening, closing = parse_open_hours(
        row["open_hours"]
    )
    return {
        "id": row["id"],
        "name": row["name"].strip(),
        "city": row["city"].strip(),
        "cuisine": row["cuisine"].strip(),
        "description": row["description"],
        "lat": float(row["lat"]),
        "lng": float(row["lng"]),
        "rating": float(row["rating"]),
        "opening_time": opening,
        "closing_time": closing,
        "is_open": parse_bool(row["is_open"]),
        "price_band": int(row["price_band"])
    }

def transform_dish(row: dict) -> dict:

    return {
        "id": row["id"],
        "restaurant_id": row["restaurant_id"],
        "name": row["name"].strip(),
        "veg_type": row["veg_type"].strip().lower(),
        "jain_friendly": parse_bool(row["jain_friendly"]),
        "spice_level": int(row["spice_level"]),
        "allergens": parse_allergens(row["allergens"]),
        "price": parse_price(row["price"]),
        "prep_minutes": int(row["prep_minutes"]),
        "rating": float(row["rating"])
    }