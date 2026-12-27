from fastapi import APIRouter
from schemas.dish import DishResponse
from schemas.restaurant import RestaurantDetailResponse, RestaurantResponse
from controllers.restaurants import get_restaurant, get_restaurant_menu, get_restaurants

router = APIRouter(prefix="/api/restaurants", tags=["Restaurants"])
router.add_api_route("", get_restaurants, methods=["GET"], response_model=list[RestaurantResponse])
router.add_api_route("/{id}", get_restaurant, methods=["GET"], response_model=RestaurantDetailResponse)
router.add_api_route("/{id}/menu", get_restaurant_menu, methods=["GET"], response_model=list[DishResponse])
