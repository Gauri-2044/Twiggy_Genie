from fastapi import APIRouter
from controllers.orders import cancel_order, get_order, get_orders, place_order, preview_order, track_order
from schemas.order import OrderPreviewResponse, OrderResponse, OrderTrackingResponse

router = APIRouter(prefix="/api/orders", tags=["Orders"])
router.add_api_route("/preview", preview_order, methods=["POST"], response_model=OrderPreviewResponse)
router.add_api_route("", place_order, methods=["POST"], response_model=OrderResponse, status_code=201)
router.add_api_route("", get_orders, methods=["GET"], response_model=list[OrderResponse])
router.add_api_route("/{id}", get_order, methods=["GET"], response_model=OrderResponse)
router.add_api_route("/{id}/track", track_order, methods=["GET"], response_model=OrderTrackingResponse)
router.add_api_route("/{id}/cancel", cancel_order, methods=["POST"], response_model=dict[str, object])
