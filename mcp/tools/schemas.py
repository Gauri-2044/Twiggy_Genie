from datetime import datetime
from decimal import Decimal
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class DishResponse(BaseModel):
    id: str
    restaurant_id: str
    name: str
    veg_type: str
    jain_friendly: bool
    spice_level: int
    allergens: list[str] | None
    price: Decimal = Field(ge=0)
    prep_minutes: int
    rating: float
    is_available: bool


class CartItemResponse(BaseModel):
    id: UUID
    quantity: int
    dish: DishResponse


class CartResponse(BaseModel):
    id: UUID
    restaurant_id: str | None
    items: list[CartItemResponse]
    total: Decimal = Field(ge=0)


class CartItemCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dish_id: str = Field(min_length=1, max_length=20)
    quantity: int = Field(ge=1, le=99)


class CartItemUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    quantity: int = Field(ge=1, le=99)


class CartItemRemovalResult(BaseModel):
    item_id: UUID
    removed: bool


class OrderStatus(str, Enum):
    PLACED = "PLACED"
    ACCEPTED = "ACCEPTED"
    PREPARING = "PREPARING"
    OUT_FOR_DELIVERY = "OUT_FOR_DELIVERY"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"


class OrderPreviewResponse(BaseModel):
    confirmation_id: str
    expires_at: datetime
    total: Decimal = Field(ge=0)
    requires_extra_approval: bool


class OrderCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    confirmation_id: str = Field(min_length=32, max_length=200)
    extra_approval: bool = False


class OrderItemResponse(BaseModel):
    dish_id: str
    dish_name: str
    unit_price: Decimal = Field(ge=0)
    quantity: int

    @field_validator("unit_price", mode="before")
    @classmethod
    def convert_paise_to_rupees(cls, value: int | Decimal) -> Decimal:
        if isinstance(value, int):
            return Decimal(value) / Decimal(100)
        return value


class OrderResponse(BaseModel):
    id: UUID
    status: OrderStatus
    total: Decimal = Field(ge=0)
    eta_minutes: int
    created_at: datetime
    items: list[OrderItemResponse]

    @field_validator("total", mode="before")
    @classmethod
    def convert_paise_to_rupees(cls, value: int | Decimal) -> Decimal:
        if isinstance(value, int):
            return Decimal(value) / Decimal(100)
        return value


class OrderStatusEvent(BaseModel):
    status: OrderStatus
    created_at: datetime


class OrderTrackingResponse(BaseModel):
    order_id: UUID
    status: OrderStatus
    events: list[OrderStatusEvent]


class OrderCancellationResult(BaseModel):
    order_id: UUID
    request_accepted: bool
