from datetime import datetime
from decimal import Decimal
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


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

    model_config = ConfigDict(from_attributes=True)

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

    model_config = ConfigDict(from_attributes=True)

    @field_validator("total", mode="before")
    @classmethod
    def convert_paise_to_rupees(cls, value: int | Decimal) -> Decimal:
        if isinstance(value, int):
            return Decimal(value) / Decimal(100)
        return value


class OrderStatusEvent(BaseModel):
    status: OrderStatus
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class OrderTrackingResponse(BaseModel):
    order_id: UUID
    status: OrderStatus
    events: list[OrderStatusEvent]


OrderConfirmationResponse = OrderPreviewResponse
