from datetime import time
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from models.profile import DietType


class RestaurantResponse(BaseModel):
    id: str
    name: str
    city: str
    cuisine: str
    rating: float
    opening_time: time
    closing_time: time
    is_open: bool
    price_band: int

    model_config = ConfigDict(from_attributes=True)


class RestaurantDetailResponse(RestaurantResponse):
    description: str
    lat: float
    lng: float


class RestaurantFilter(BaseModel):
    model_config = ConfigDict(extra="forbid")

    search: str | None = Field(default=None, max_length=200)
    city: str | None = Field(default=None, max_length=100)
    cuisine: str | None = Field(default=None, max_length=100)
    diet: DietType | None = None
    max_price: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    min_rating: float | None = Field(default=None, ge=0, le=5)
    max_eta: int | None = Field(default=None, gt=0, le=240)
    sort_by: Literal["name", "rating", "price_band", "city"] = "rating"
    sort_order: Literal["asc", "desc"] = "desc"
    page: int = Field(default=1, ge=1)
    limit: int = Field(default=20, ge=1, le=100)
