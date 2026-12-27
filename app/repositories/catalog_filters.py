from sqlalchemy.sql.elements import ColumnElement

from models.dish import Dish
from models.profile import DietType


def dish_diet_clause(diet: DietType) -> ColumnElement[bool]:
    if diet is DietType.JAIN:
        return Dish.jain_friendly.is_(True)

    dish_types = {
        DietType.VEG: ("veg",),
        DietType.NONVEG: ("nonveg",),
        DietType.EGGETARIAN: ("egg", "veg"),
    }
    return Dish.veg_type.in_(dish_types[diet])
