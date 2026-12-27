"""Favorite dish endpoints.

API root: /api/favorites

GET    /api/favorites             Get favorite dishes
POST   /api/favorites/{dish_id}   Add a favorite dish
DELETE /api/favorites/{dish_id}  Remove a favorite dish
"""

from fastapi import APIRouter, status
from controllers.favorites import add_favorite, get_favorites, remove_favorite

router = APIRouter(prefix="/api/favorites", tags=["Favorites"])

router.add_api_route(
    "", get_favorites, methods=["GET"], status_code=status.HTTP_501_NOT_IMPLEMENTED
)
router.add_api_route(
    "/{dish_id}",
    add_favorite,
    methods=["POST"],
    status_code=status.HTTP_501_NOT_IMPLEMENTED,
)
router.add_api_route(
    "/{dish_id}",
    remove_favorite,
    methods=["DELETE"],
    status_code=status.HTTP_501_NOT_IMPLEMENTED,
)
