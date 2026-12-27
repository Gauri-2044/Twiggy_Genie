from fastapi import APIRouter, status
from controllers.carts import add_cart_item, clear_cart, get_cart, remove_cart_item, update_cart_item
from schemas.cart import CartItemResponse, CartResponse

router = APIRouter(prefix="/api/cart", tags=["Cart"])
router.add_api_route("", get_cart, methods=["GET"], response_model=CartResponse)
router.add_api_route("/items", add_cart_item, methods=["POST"], response_model=CartItemResponse, status_code=status.HTTP_201_CREATED)
router.add_api_route("/items/{id}", update_cart_item, methods=["PATCH"], response_model=CartItemResponse)
router.add_api_route("/items/{id}", remove_cart_item, methods=["DELETE"], status_code=status.HTTP_204_NO_CONTENT)
router.add_api_route("", clear_cart, methods=["DELETE"], status_code=status.HTTP_204_NO_CONTENT)
