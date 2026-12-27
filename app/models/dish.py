from sqlalchemy import (
    String, Integer, Boolean, Float,
    ForeignKey, Index, CheckConstraint, text
)

from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db import Base


class Dish(Base):

    __tablename__ = "dishes"

    __table_args__ = (
        CheckConstraint("price >= 0"),
        CheckConstraint("prep_minutes > 0"),
        CheckConstraint("rating BETWEEN 0 AND 5"),
        CheckConstraint(
            "spice_level BETWEEN 0 AND 5",
            name="ck_dishes_spice_level",
        ),
        CheckConstraint(
            "veg_type IN ('veg','nonveg','egg')",
            name="ck_dishes_veg_type",
        ),
        Index(
            "ix_dishes_restaurant_diet",
            "restaurant_id", "veg_type"
        ),
        Index(
            "ix_dishes_allergens",
            "allergens",
            postgresql_using="gin"
        ),
    )

    id: Mapped[str] = mapped_column(
        String(20), primary_key=True
    )

    restaurant_id: Mapped[str] = mapped_column(
        ForeignKey("restaurants.id"),
        nullable=False
    )

    name: Mapped[str] = mapped_column(String(200))

    veg_type: Mapped[str] = mapped_column(String(20))

    jain_friendly: Mapped[bool] = mapped_column(Boolean)

    spice_level: Mapped[int] = mapped_column(Integer)

    allergens: Mapped[list[str] | None] = mapped_column(
        ARRAY(String), nullable=True
    )

    price: Mapped[int] = mapped_column(Integer)

    prep_minutes: Mapped[int] = mapped_column(Integer)

    rating: Mapped[float] = mapped_column(Float)

    is_available: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=text("true")
    )

    restaurant: Mapped["Restaurant"] = relationship(back_populates="dishes")
    cart_items: Mapped[list["CartItem"]] = relationship(back_populates="dish")
    order_items: Mapped[list["OrderItem"]] = relationship(back_populates="dish")
    favorites: Mapped[list["Favorite"]] = relationship(back_populates="dish")