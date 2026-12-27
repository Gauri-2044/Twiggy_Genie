from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from models.cart import Cart
from repositories import cart_repository, dish_repository, restaurant_repository
from repositories.user_repository import lock_user_for_update
from schemas.cart import CartItemCreate, CartItemUpdate
from services.errors import InvalidResourceData, ResourceNotFound
from services.profile_service import get_profile
from services.catalog_rules import dish_is_allowed
from services.transactions import commit_or_rollback


async def get_cart(db: AsyncSession, user_id: UUID) -> Cart:
    cart = await cart_repository.get_cart(db, user_id)
    if cart is None:
        # Give clients a stable cart ID before their first write.
        async with commit_or_rollback(db):
            await lock_user_for_update(db, user_id)
            cart = await cart_repository.get_or_create_cart(db, user_id)
    return cart


def cart_total(cart: Cart) -> int:
    return sum(item.dish.price * item.quantity for item in cart.items)


async def add_item(db: AsyncSession, user_id: UUID, payload: CartItemCreate):
    async with commit_or_rollback(db):
        await lock_user_for_update(db, user_id)
        dish = await dish_repository.get_dish(db, payload.dish_id)
        if dish is None or not dish.is_available:
            raise ResourceNotFound("Available dish not found")
        profile = await get_profile(db, user_id)
        if not dish_is_allowed(dish, profile):
            raise InvalidResourceData("Dish conflicts with the user's diet or allergen restrictions")
        restaurant = await restaurant_repository.get_restaurant(db, dish.restaurant_id)
        if restaurant is None or not restaurant.is_open:
            raise InvalidResourceData("Closed restaurants cannot accept cart items")
        cart = await cart_repository.get_or_create_cart(db, user_id)
        if cart.restaurant_id not in (None, dish.restaurant_id):
            raise InvalidResourceData("A cart can contain dishes from one restaurant. Clear it first.")
        cart.restaurant_id = dish.restaurant_id
        existing = next((item for item in cart.items if item.dish_id == payload.dish_id), None)
        if existing is not None and existing.quantity + payload.quantity > 99:
            raise InvalidResourceData("Cart item quantity cannot exceed 99")
        item = await cart_repository.add_cart_item(db, user_id, payload.dish_id, payload.quantity)
        item.dish = dish
    return item


async def update_item(db: AsyncSession, user_id: UUID, item_id: UUID, payload: CartItemUpdate):
    async with commit_or_rollback(db):
        await lock_user_for_update(db, user_id)
        item = await cart_repository.update_cart_item(db, user_id, item_id, payload.quantity)
        if item is None:
            raise ResourceNotFound("Cart item not found")
    return item


async def remove_item(db: AsyncSession, user_id: UUID, item_id: UUID) -> None:
    async with commit_or_rollback(db):
        await lock_user_for_update(db, user_id)
        if not await cart_repository.remove_cart_item(db, user_id, item_id):
            raise ResourceNotFound("Cart item not found")
        cart = await cart_repository.get_cart(db, user_id)
        if cart is not None and not cart.items:
            cart.restaurant_id = None


async def clear_cart(db: AsyncSession, user_id: UUID) -> None:
    async with commit_or_rollback(db):
        await lock_user_for_update(db, user_id)
        await cart_repository.clear_cart(db, user_id)
