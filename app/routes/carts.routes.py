"""Cart endpoints.

API root: /api/cart

GET    /api/cart             View current cart
POST   /api/cart/items       Add a dish
PATCH  /api/cart/items/{id}  Update item quantity
DELETE /api/cart/items/{id}  Remove an item
DELETE /api/cart             Clear cart
"""

from fastapi import APIRouter, status

from controllers.carts import (
    add_cart_item,
    clear_cart,
    get_cart,
    remove_cart_item,
    update_cart_item,
)

router = APIRouter(prefix="/api/cart", tags=["Cart"])

router.add_api_route(
    "", get_cart, methods=["GET"], status_code=status.HTTP_501_NOT_IMPLEMENTED
)
router.add_api_route(
    "/items",
    add_cart_item,
    methods=["POST"],
    status_code=status.HTTP_501_NOT_IMPLEMENTED,
)
router.add_api_route(
    "/items/{id}",
    update_cart_item,
    methods=["PATCH"],
    status_code=status.HTTP_501_NOT_IMPLEMENTED,
)
router.add_api_route(
    "/items/{id}",
    remove_cart_item,
    methods=["DELETE"],
    status_code=status.HTTP_501_NOT_IMPLEMENTED,
)
router.add_api_route(
    "", clear_cart, methods=["DELETE"], status_code=status.HTTP_501_NOT_IMPLEMENTED
)