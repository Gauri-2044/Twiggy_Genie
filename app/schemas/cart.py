from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from schemas.dish import DishResponse


class CartItemCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dish_id: str = Field(min_length=1, max_length=20)
    quantity: int = Field(ge=1, le=99)


class CartItemUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    quantity: int = Field(ge=1, le=99)


class CartItemResponse(BaseModel):
    id: UUID
    quantity: int
    dish: DishResponse

    model_config = ConfigDict(from_attributes=True)


class CartResponse(BaseModel):
    id: UUID
    restaurant_id: str | None
    items: list[CartItemResponse]
    total: Decimal = Field(ge=0)

    model_config = ConfigDict(from_attributes=True)
