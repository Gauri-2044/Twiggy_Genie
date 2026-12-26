import uuid

from sqlalchemy import (
    String, Integer, ForeignKey,
    DateTime, Boolean, JSON
)
from sqlalchemy.orm import Mapped, mapped_column

from db import Base

class Confirmation(Base):

    __tablename__ = "confirmations"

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