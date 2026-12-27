"""Restaurant and menu endpoints.

API root: /api/restaurants

GET /api/restaurants            List, search, filter, and sort restaurants
GET /api/restaurants/{id}       Get restaurant details
GET /api/restaurants/{id}/menu  Get restaurant menu

List query parameters: search, city, cuisine, diet, max_price, min_rating,
max_eta, sort_by, sort_order, page, limit.
"""

from fastapi import APIRouter, status

from controllers.restaurants import (
    get_restaurant,
    get_restaurant_menu,
    get_restaurants,
)

router = APIRouter(prefix="/api/restaurants", tags=["Restaurants"])

router.add_api_route(
    "",
    get_restaurants,
    methods=["GET"],
    status_code=status.HTTP_501_NOT_IMPLEMENTED,
)
router.add_api_route(
    "/{id}",
    get_restaurant,
    methods=["GET"],
    status_code=status.HTTP_501_NOT_IMPLEMENTED,
)
router.add_api_route(
    "/{id}/menu",
    get_restaurant_menu,
    methods=["GET"],
    status_code=status.HTTP_501_NOT_IMPLEMENTED,
)

