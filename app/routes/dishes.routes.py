from fastapi import APIRouter
from controllers.dishes import get_dish, search_dishes
from schemas.dish import DishResponse

router = APIRouter(prefix="/api/dishes", tags=["Dishes"])
router.add_api_route("", search_dishes, methods=["GET"], response_model=list[DishResponse])
router.add_api_route("/{id}", get_dish, methods=["GET"], response_model=DishResponse)
