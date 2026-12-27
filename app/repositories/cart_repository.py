from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from models.cart import Cart, CartItem


async def get_cart(db: AsyncSession, user_id: UUID) -> Cart | None:
    return await db.scalar(
        select(Cart)
        .options(selectinload(Cart.items).selectinload(CartItem.dish))
        .where(Cart.user_id == user_id)
    )


async def get_or_create_cart(db: AsyncSession, user_id: UUID) -> Cart:
    cart = await get_cart(db, user_id)
    if cart is not None:
        return cart
    # Mark the empty collection as loaded. The controller serializes cart.items
    # after this helper returns; an uninitialized relationship would try to
    # lazy-load on attribute access in async code and raise MissingGreenlet.
    cart = Cart(user_id=user_id, items=[])
    db.add(cart)
    await db.flush()
    return cart


async def add_cart_item(
    db: AsyncSession,
    user_id: UUID,
    dish_id: str,
    quantity: int,
) -> CartItem:
    cart = await get_or_create_cart(db, user_id)
    item = await db.scalar(
        select(CartItem).where(
            CartItem.cart_id == cart.id,
            CartItem.dish_id == dish_id,
        ).options(selectinload(CartItem.dish))
    )
    if item is None:
        item = CartItem(cart_id=cart.id, dish_id=dish_id, quantity=quantity)
        db.add(item)
    else:
        item.quantity += quantity
    cart.version += 1
    await db.flush()
    return item


async def update_cart_item(
    db: AsyncSession,
    user_id: UUID,
    item_id: UUID,
    quantity: int,
) -> CartItem | None:
    item = await db.scalar(
        select(CartItem)
        .join(Cart, Cart.id == CartItem.cart_id)
        .options(selectinload(CartItem.cart), selectinload(CartItem.dish))
        .where(Cart.user_id == user_id, CartItem.id == item_id)
    )
    if item is None:
        return None
    item.quantity = quantity
    item.cart.version += 1
    await db.flush()
    return item


async def remove_cart_item(
    db: AsyncSession,
    user_id: UUID,
    item_id: UUID,
) -> bool:
    item = await db.scalar(
        select(CartItem)
        .join(Cart, Cart.id == CartItem.cart_id)
        .options(selectinload(CartItem.cart))
        .where(Cart.user_id == user_id, CartItem.id == item_id)
    )
    if item is None:
        return False
    item.cart.version += 1
    await db.delete(item)
    await db.flush()
    return True


async def clear_cart(db: AsyncSession, user_id: UUID) -> bool:
    cart = await get_cart(db, user_id)
    if cart is None:
        return False
    cart.items.clear()
    cart.restaurant_id = None
    cart.version += 1
    await db.flush()
    return True
