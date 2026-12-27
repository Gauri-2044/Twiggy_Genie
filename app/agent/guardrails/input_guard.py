import re

from services.errors import InvalidResourceData

_BUDGET = re.compile(r"(?:under|below|less than|budget(?: is)?|₹|rs\.?\s*)\s*₹?\s*(\d{2,6})", re.I)
_ALLERGEN = re.compile(r"\b(?:no|without|allergic to|avoid)\s+(peanuts?|groundnuts?|dairy|milk|gluten|wheat|eggs?|shellfish|prawns?|soy|soya)\b", re.I)
_DIET = re.compile(r"\b(jain|vegetarian|veg|eggetarian|non[- ]?veg|nonvegetarian)\b", re.I)


def validate_message(message: str) -> str:
    cleaned = message.strip()
    if not cleaned:
        raise InvalidResourceData("Message cannot be empty")
    if len(cleaned) > 4000:
        raise InvalidResourceData("Message is too long")
    return cleaned


def update_constraints(message: str, profile: dict, current: dict) -> dict:
    constraints = {
        "diet": current.get("diet_override") or profile["diet"],
        "diet_override": current.get("diet_override"),
        "allergen_additions": list(current.get("allergen_additions") or []),
        "budget_override": current.get("budget_override"),
    }
    constraints["allergens"] = sorted(
        {*(item.lower() for item in (profile.get("allergens") or [])), *constraints["allergen_additions"]}
    )
    constraints["budget"] = float(constraints["budget_override"] or profile.get("default_budget", 500))
    budget_match = _BUDGET.search(message)
    if budget_match:
        constraints["budget_override"] = float(budget_match.group(1))
        constraints["budget"] = constraints["budget_override"]
    diet_match = _DIET.search(message)
    if diet_match:
        diet = diet_match.group(1).lower().replace("-", "").replace(" ", "")
        normalized_diet = "nonveg" if diet in {"nonveg", "nonvegetarian"} else diet
        if normalized_diet == "vegetarian":
            normalized_diet = "veg"
        constraints["diet"] = normalized_diet
        constraints["diet_override"] = normalized_diet
    additions = {item.lower() for item in constraints["allergen_additions"]}
    aliases = {"peanuts": "peanut", "peanut": "peanut", "groundnut": "peanut", "groundnuts": "peanut", "milk": "dairy", "egg": "egg", "eggs": "egg", "prawns": "shellfish", "wheat": "gluten", "soya": "soy"}
    for match in _ALLERGEN.finditer(message):
        term = match.group(1).lower()
        additions.add(aliases.get(term, term))
    constraints["allergen_additions"] = sorted(additions)
    constraints["allergens"] = sorted(
        {*(item.lower() for item in (profile.get("allergens") or [])), *additions}
    )
    return constraints
