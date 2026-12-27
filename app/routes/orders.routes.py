"""Order endpoints.

API root: /api/orders

POST /api/orders/preview       Validate cart and create a confirmation ID
POST /api/orders               Place a confirmed order
GET  /api/orders               Get order history
GET  /api/orders/{id}          Get order details
GET  /api/orders/{id}/track    Track order status
POST /api/orders/{id}/cancel   Cancel an order

Order placement requires a valid, unexpired confirmation ID owned by the
current user and a cart matching the previewed state.
"""

from fastapi import APIRouter, status

from controllers.orders import (
    cancel_order,
    get_order,
    get_orders,
    place_order,
    preview_order,
    track_order,
)

router = APIRouter(prefix="/api/orders", tags=["Orders"])

router.add_api_route(
    "/preview",
    preview_order,
    methods=["POST"],
    status_code=status.HTTP_501_NOT_IMPLEMENTED,
)
router.add_api_route(
    "", place_order, methods=["POST"], status_code=status.HTTP_501_NOT_IMPLEMENTED
)
router.add_api_route(
    "", get_orders, methods=["GET"], status_code=status.HTTP_501_NOT_IMPLEMENTED
)
router.add_api_route(
    "/{id}",
    get_order,
    methods=["GET"],
    status_code=status.HTTP_501_NOT_IMPLEMENTED,
)
router.add_api_route(
    "/{id}/track",
    track_order,
    methods=["GET"],
    status_code=status.HTTP_501_NOT_IMPLEMENTED,
)
router.add_api_route(
    "/{id}/cancel",
    cancel_order,
    methods=["POST"],
    status_code=status.HTTP_501_NOT_IMPLEMENTED,
)