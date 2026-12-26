import uuid

from sqlalchemy import (
    ForeignKey, Integer,
    UniqueConstraint, CheckConstraint
)
from sqlalchemy.orm import Mapped, mapped_column

from db import Base


class Cart(Base):

    __tablename__ = "carts"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id"),
        unique=True
    )

    restaurant_id: Mapped[str | None] = mapped_column(
        ForeignKey("restaurants.id"),
        nullable=True
    )

    version: Mapped[int] = mapped_column(
        Integer, default=1
    )


class CartItem(Base):

    __tablename__ = "cart_items"

    __table_args__ = (
        UniqueConstraint("cart_id", "dish_id"),
        CheckConstraint("quantity > 0"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4
    )

    cart_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("carts.id", ondelete="CASCADE")
    )

    dish_id: Mapped[str] = mapped_column(
        ForeignKey("dishes.id")
    )

    quantity: Mapped[int] = mapped_column(Integer)