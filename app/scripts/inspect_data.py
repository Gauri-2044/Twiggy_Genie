import csv
from pathlib import Path
from decimal import Decimal
from datetime import time

BASE_DIR = Path(__file__).resolve().parents[1]

DATA_DIR = BASE_DIR / "data/twiggy_genie_v1"
RESTAURANTS_FILE = DATA_DIR / "restaurants.csv"
DISHES_FILE = DATA_DIR / "dishes.csv"

def read_csv(file_path):
    # Open CSV file
    # Read using DictReader
    # Convert records into a list
    # Return records
    with open(
    file_path,
    mode="r",
    encoding="utf-8-sig",
    newline=""
) as file:
        reader = csv.DictReader(file)
        records = list(reader)
    return records

def main() -> None:
    restaurants = read_csv(RESTAURANTS_FILE)
    dishes = read_csv(DISHES_FILE)

    print("===== RESTAURANT DATA =====")
    print(f"Total Restaurants: {len(restaurants)}")
    print(f"Columns: {list(restaurants[0].keys())}")
    print(f"Unique Cities: {len(set(r['city'] for r in restaurants))}")

    print("===== DISH DATA =====")
    print(f"Total Dishes: {len(dishes)}")
    print(f"Columns: {list(dishes[0].keys())}")
    print(f"Veg Types: {len(set(d['veg_type'] for d in dishes))}")
    print(f"Allergens: {len(set(d['allergens'] for d in dishes))}")
    print(f"Missing Allergens: {sum(1 for d in dishes if not d['allergens'])}")
    print(
        "Duplicate IDs: "
        f"{len(dishes) - len({dish['id'] for dish in dishes})}"
    )

    print("===== TYPE VERIFICATION =====")

    print("Dishes:")
    for key in dishes[0]:
        print(f"{key}: {type(dishes[0][key])}")

    print("Restaurants:")
    for key in restaurants[0]:
        print(f"{key}: {type(restaurants[0][key])}")

# NOTE : All are STR

#Type conversion
def parse_price(value: str) -> int:
    return int(Decimal(value) * 100)

def parse_bool(value: str) -> bool:

    value = value.strip().lower()

    if value == "true":
        return True

    if value == "false":
        return False

    raise ValueError(f"Invalid boolean: {value}")

def parse_allergens(value: str) -> list[str] | None:

    if not value or not value.strip():
        return None

    return [
        item.strip().lower()
        for item in value.split(";")
        if item.strip()
    ]


def parse_open_hours(value: str) -> tuple[time, time]:

    opening, closing = value.split("-")

    return (
        time.fromisoformat(opening.strip()),
        time.fromisoformat(closing.strip())
    )


if __name__ == "__main__":
    main()
