import uuid

from sqlalchemy import (
    String, Integer, ForeignKey,
    CheckConstraint, DateTime, func
)
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from db import Base


class User(Base):

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    email: Mapped[str | None] = mapped_column(
        String(255), unique=True, nullable=True
    )

    auth_provider: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="supabase",
        server_default="supabase"
    )

    created_at = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )


class Profile(Base):

    __tablename__ = "profiles"

    __table_args__ = (
        CheckConstraint(
            "diet IN ('veg','nonveg','jain','eggetarian')"
        ),
        CheckConstraint("default_budget >= 0"),
        CheckConstraint("hard_budget >= 0"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True
    )

    diet: Mapped[str] = mapped_column(
        String(20), nullable=False
    )

    allergens: Mapped[list[str]] = mapped_column(
        ARRAY(String), default=list, nullable=False
    )

    city: Mapped[str] = mapped_column(
        String(100), nullable=False
    )

    default_budget: Mapped[int] = mapped_column(
        Integer, default=50000
    )

    hard_budget: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )