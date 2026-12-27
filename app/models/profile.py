from __future__ import annotations

import enum
import uuid
from decimal import Decimal

from sqlalchemy import CheckConstraint, Enum, ForeignKey, Numeric, String, text
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db import Base
from models.mixins import TimestampMixin

class DietType(str, enum.Enum):
    VEG = "veg"
    NONVEG = "nonveg"
    JAIN = "jain"
    EGGETARIAN = "eggetarian"

class Profile(TimestampMixin, Base):
    __tablename__ = "profiles"

    __table_args__ = (
        CheckConstraint(
            "diet IN ('veg','nonveg','jain','eggetarian')"
        ),
        CheckConstraint("default_budget >= 0"),
        CheckConstraint("hard_budget >= 0"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )

    full_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        default="User",
        server_default="User",
    )

    phone: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True
    )

    city: Mapped[str] = mapped_column(String(100))

    diet: Mapped[DietType] = mapped_column(
        Enum(
            DietType,
            name="diet_type",
            native_enum=False,
            create_constraint=False,
            values_callable=lambda values: [item.value for item in values],
            length=20,
        ),
        nullable=False,
    )

    allergens: Mapped[list[str]] = mapped_column(
        ARRAY(String),
        default=list,
        nullable=False,
    )

    default_budget: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        default=Decimal("500.00"),
        server_default=text("500.00"),
        nullable=False,
    )

    hard_budget: Mapped[int | None] = mapped_column(nullable=True)

    user: Mapped["User"] = relationship(back_populates="profile")
