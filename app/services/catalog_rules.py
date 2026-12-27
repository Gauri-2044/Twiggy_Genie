from models.dish import Dish
from collections.abc import Iterable

from models.profile import DietType, Profile


def dish_is_allowed(dish: Dish, profile: Profile) -> bool:
    return dish_is_allowed_for(dish, profile.diet, profile.allergens)


def dish_is_allowed_for(dish: Dish, diet: DietType | str, allergens: Iterable[str]) -> bool:
    if isinstance(diet, str):
        diet = DietType(diet)
    if diet is DietType.JAIN:
        diet_ok = dish.jain_friendly
    elif diet is DietType.VEG:
        diet_ok = dish.veg_type == "veg"
    elif diet is DietType.EGGETARIAN:
        diet_ok = dish.veg_type in {"veg", "egg"}
    else:
        diet_ok = dish.veg_type == "nonveg"
    blocked = {item.strip().lower() for item in allergens}
    dish_allergens = {item.strip().lower() for item in (dish.allergens or [])}
    return diet_ok and not blocked.intersection(dish_allergens)
