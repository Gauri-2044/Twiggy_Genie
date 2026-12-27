from fastapi import APIRouter, status
from controllers.favorites import add_favorite, get_favorites, remove_favorite
from schemas.favorite import FavoriteResponse

router = APIRouter(prefix="/api/favorites", tags=["Favorites"])
router.add_api_route("", get_favorites, methods=["GET"], response_model=list[FavoriteResponse])
router.add_api_route("/{dish_id}", add_favorite, methods=["POST"], response_model=FavoriteResponse, status_code=status.HTTP_201_CREATED)
router.add_api_route("/{dish_id}", remove_favorite, methods=["DELETE"], status_code=status.HTTP_204_NO_CONTENT)
