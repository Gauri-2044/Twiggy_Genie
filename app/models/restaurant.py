from datetime import time

from sqlalchemy import (
    String, Text, Float, Boolean,
    Integer, Time, Index
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db import Base


class Restaurant(Base):

    __tablename__ = "restaurants"

    __table_args__ = (
        Index("ix_restaurants_city_cuisine", "city", "cuisine"),
    )

    id: Mapped[str] = mapped_column(
        String(20), primary_key=True
    )

    name: Mapped[str] = mapped_column(String(200))

    city: Mapped[str] = mapped_column(String(100))

    cuisine: Mapped[str] = mapped_column(String(100))

    description: Mapped[str] = mapped_column(Text)

    lat: Mapped[float] = mapped_column(Float)

    lng: Mapped[float] = mapped_column(Float)

    rating: Mapped[float] = mapped_column(Float)

    opening_time: Mapped[time] = mapped_column(Time)

    closing_time: Mapped[time] = mapped_column(Time)

    is_open: Mapped[bool] = mapped_column(
        Boolean, default=True
    )

    price_band: Mapped[int] = mapped_column(Integer)

    dishes: Mapped[list["Dish"]] = relationship(back_populates="restaurant")