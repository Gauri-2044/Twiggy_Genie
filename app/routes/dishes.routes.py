"""Dish search and detail endpoints.

API root: /api/dishes

GET /api/dishes       Search dishes across restaurants
GET /api/dishes/{id}  Get dish details

Search query parameters: search, diet, exclude_allergens, spice_level,
max_price, max_eta.
"""

from fastapi import APIRouter, status

from controllers.dishes import get_dish, search_dishes

router = APIRouter(prefix="/api/dishes", tags=["Dishes"])

router.add_api_route(
    "",
    search_dishes,
    methods=["GET"],
    status_code=status.HTTP_501_NOT_IMPLEMENTED,
)
router.add_api_route(
    "/{id}",
    get_dish,
    methods=["GET"],
    status_code=status.HTTP_501_NOT_IMPLEMENTED,
)