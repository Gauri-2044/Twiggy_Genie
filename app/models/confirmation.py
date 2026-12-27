import uuid
from sqlalchemy import (
    String, Integer, ForeignKey,
    DateTime, Boolean, JSON, CheckConstraint
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from db import Base

class OrderConfirmation(Base):

    __tablename__ = "confirmations"
    __table_args__ = (
        CheckConstraint("cart_version > 0", name="ck_confirmations_cart_version"),
        CheckConstraint("total >= 0", name="ck_confirmations_total"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4
    )

    token_hash: Mapped[str] = mapped_column(
        String(64), unique=True
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id")
    )

    cart_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("carts.id")
    )

    cart_version: Mapped[int] = mapped_column(Integer)

    total: Mapped[int] = mapped_column(Integer)

    checkout_snapshot = mapped_column(
        JSON, nullable=False
    )

    expires_at = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    used_at = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    requires_extra_approval: Mapped[bool] = mapped_column(
        Boolean, default=False
    )

    extra_approved_at = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    user: Mapped["User"] = relationship()
    cart: Mapped["Cart"] = relationship()
    order: Mapped["Order | None"] = relationship(
        back_populates="confirmation",
        uselist=False,
    )

Confirmation = OrderConfirmation