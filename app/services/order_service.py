import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from models.confirmation import OrderConfirmation
from models.order import Order, OrderItem
from repositories import cart_repository, confirmation_repository, order_repository, restaurant_repository
from repositories.user_repository import lock_user_for_update
from schemas.order import OrderCreate
from services.errors import InvalidResourceData, ResourceNotFound, ServiceConflict
from services.profile_service import get_profile
from services.catalog_rules import dish_is_allowed
from services.transactions import commit_or_rollback

CONFIRMATION_TTL = timedelta(minutes=10)
EXTRA_APPROVAL_TOTAL_PAISE = 200_000


def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


async def preview_order(db: AsyncSession, user_id: UUID):
    async with commit_or_rollback(db):
        await lock_user_for_update(db, user_id)
        cart = await cart_repository.get_cart(db, user_id)
        if cart is None or not cart.items:
            raise InvalidResourceData("Cannot preview an empty cart")
        if any(not item.dish.is_available for item in cart.items):
            raise ServiceConflict("A dish in your cart is no longer available")
        profile = await get_profile(db, user_id)
        if any(not dish_is_allowed(item.dish, profile) for item in cart.items):
            raise InvalidResourceData("Cart contains a dish that conflicts with the current profile restrictions")
        restaurant = await restaurant_repository.get_restaurant(db, cart.restaurant_id) if cart.restaurant_id else None
        if restaurant is None or not restaurant.is_open:
            raise ServiceConflict("The cart restaurant is closed and cannot accept this order")
        total = sum(item.dish.price * item.quantity for item in cart.items)
        token = secrets.token_urlsafe(32)
        expires = datetime.now(timezone.utc) + CONFIRMATION_TTL
        snapshot = [
            {"dish_id": item.dish_id, "dish_name": item.dish.name,
             "unit_price": item.dish.price, "quantity": item.quantity}
            for item in cart.items
        ]
        confirmation = OrderConfirmation(
            token_hash=_token_hash(token), user_id=user_id, cart_id=cart.id,
            cart_version=cart.version, total=total, checkout_snapshot=snapshot,
            expires_at=expires, requires_extra_approval=total > EXTRA_APPROVAL_TOTAL_PAISE,
        )
        await confirmation_repository.create_confirmation(db, confirmation)
    return token, confirmation


async def place_order(db: AsyncSession, user_id: UUID, payload: OrderCreate):
    async with commit_or_rollback(db):
        await lock_user_for_update(db, user_id)
        cart = await cart_repository.get_cart(db, user_id)
        if cart is None or not cart.items:
            raise InvalidResourceData("Cannot place an order from an empty cart")
        confirmation = await confirmation_repository.get_confirmation(
            db, user_id, _token_hash(payload.confirmation_id)
        )
        if confirmation is None or confirmation.cart_id != cart.id:
            raise ServiceConflict("Confirmation is invalid, expired, or already used")
        if confirmation.cart_version != cart.version:
            raise ServiceConflict("Cart changed after preview. Preview the order again.")
        profile = await get_profile(db, user_id)
        if any(not item.dish.is_available for item in cart.items):
            raise ServiceConflict("A dish is no longer available. Preview the cart again.")
        if any(not dish_is_allowed(item.dish, profile) for item in cart.items):
            raise InvalidResourceData("Cart no longer matches the user's diet or allergen restrictions")
        restaurant = await restaurant_repository.get_restaurant(db, cart.restaurant_id) if cart.restaurant_id else None
        if restaurant is None or not restaurant.is_open:
            raise ServiceConflict("The cart restaurant is closed and cannot accept this order")
        if confirmation.requires_extra_approval and not payload.extra_approval:
            raise ServiceConflict("Order total requires an explicit extra approval")
        if confirmation.requires_extra_approval:
            confirmation.extra_approved_at = datetime.now(timezone.utc)
        consumed = await confirmation_repository.consume_confirmation(
            db, user_id=user_id, cart_id=cart.id, cart_version=cart.version,
            token_hash=_token_hash(payload.confirmation_id),
        )
        if consumed is None:
            raise ServiceConflict("Confirmation is invalid, expired, or already used")
        snapshot = confirmation.checkout_snapshot
        eta = max(item.dish.prep_minutes for item in cart.items)
        order = Order(
            user_id=user_id, restaurant_id=cart.restaurant_id,
            confirmation_id=confirmation.id, status="PLACED",
            total=confirmation.total, eta_minutes=eta,
        )
        for line in snapshot:
            order.items.append(OrderItem(**line))
        await order_repository.create_order(db, order)
        await order_repository.add_status_event(db, order.id, "PLACED")
        await cart_repository.clear_cart(db, user_id)
        await db.refresh(order, attribute_names=["created_at"])
    return order


async def list_orders(db: AsyncSession, user_id: UUID, *, page: int = 1, limit: int = 20):
    return await order_repository.list_orders(db, user_id, offset=(page - 1) * limit, limit=limit)


async def get_order(db: AsyncSession, user_id: UUID, order_id: UUID):
    order = await order_repository.get_order(db, user_id, order_id)
    if order is None:
        raise ResourceNotFound("Order not found")
    return order


async def track_order(db: AsyncSession, user_id: UUID, order_id: UUID):
    order = await get_order(db, user_id, order_id)
    return {"order_id": order.id, "status": order.status, "events": order.events}


async def cancel_order(db: AsyncSession, user_id: UUID, order_id: UUID):
    async with commit_or_rollback(db):
        order = await order_repository.get_order(db, user_id, order_id)
        if order is None:
            raise ResourceNotFound("Order not found")
        if order.status not in {"PLACED", "ACCEPTED"}:
            raise ServiceConflict("This order can no longer be cancelled")
        order.status = "CANCELLED"
        order.next_transition_at = None
        await order_repository.add_status_event(db, order.id, "CANCELLED")
    return order
