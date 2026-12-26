import uuid

from sqlalchemy import (
    String, Integer, ForeignKey,
    DateTime, CheckConstraint, func
)
from sqlalchemy.orm import Mapped, mapped_column

from db import Base


class Order(Base):

    __tablename__ = "orders"

    __table_args__ = (
        CheckConstraint("total >= 0"),
        CheckConstraint(
            "status IN ('PLACED','ACCEPTED',"
            "'PREPARING','OUT_FOR_DELIVERY',"
            "'DELIVERED','CANCELLED')"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id"), index=True
    )

    restaurant_id: Mapped[str] = mapped_column(
        ForeignKey("restaurants.id")
    )

    confirmation_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("confirmations.id"),
        unique=True
    )

    status: Mapped[str] = mapped_column(
        String(30), default="PLACED"
    )

    total: Mapped[int] = mapped_column(Integer)

    eta_minutes: Mapped[int] = mapped_column(Integer)

    created_at = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    next_transition_at = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True
    )


class OrderItem(Base):

    __tablename__ = "order_items"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4
    )

    order_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("orders.id"), index=True
    )

    dish_id: Mapped[str] = mapped_column(
        ForeignKey("dishes.id")
    )

    dish_name: Mapped[str] = mapped_column(String(200))

    unit_price: Mapped[int] = mapped_column(Integer)

    quantity: Mapped[int] = mapped_column(Integer)


class OrderEvent(Base):

    __tablename__ = "order_events"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4
    )

    order_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("orders.id"), index=True
    )

    status: Mapped[str] = mapped_column(String(30))

    created_at = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )