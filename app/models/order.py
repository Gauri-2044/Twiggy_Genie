import uuid

from sqlalchemy import (
    String, Integer, ForeignKey,
    DateTime, CheckConstraint, func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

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

    user: Mapped["User"] = relationship(back_populates="orders")
    restaurant: Mapped["Restaurant"] = relationship()
    confirmation: Mapped["OrderConfirmation"] = relationship(
        back_populates="order",
    )
    items: Mapped[list["OrderItem"]] = relationship(
        back_populates="order",
        cascade="all, delete-orphan",
    )
    events: Mapped[list["OrderStatusHistory"]] = relationship(
        back_populates="order",
        cascade="all, delete-orphan",
        order_by="OrderStatusHistory.created_at",
    )


class OrderItem(Base):

    __tablename__ = "order_items"
    __table_args__ = (
        CheckConstraint("unit_price >= 0", name="ck_order_items_unit_price"),
        CheckConstraint("quantity > 0", name="ck_order_items_quantity"),
    )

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

    order: Mapped["Order"] = relationship(back_populates="items")
    dish: Mapped["Dish"] = relationship(back_populates="order_items")


class OrderStatusHistory(Base):

    __tablename__ = "order_events"
    __table_args__ = (
        CheckConstraint(
            "status IN ('PLACED','ACCEPTED','PREPARING',"
            "'OUT_FOR_DELIVERY','DELIVERED','CANCELLED')",
            name="ck_order_events_status",
        ),
    )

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

    order: Mapped["Order"] = relationship(back_populates="events")


OrderEvent = OrderStatusHistory