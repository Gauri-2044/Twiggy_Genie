from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from models.profile import DietType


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

    model_config = ConfigDict(from_attributes=True)

    @field_validator("price", mode="before")
    @classmethod
    def convert_paise_to_rupees(cls, value: int | Decimal) -> Decimal:
        if isinstance(value, int):
            return Decimal(value) / Decimal(100)
        return value


class DishFilter(BaseModel):
    model_config = ConfigDict(extra="forbid")

    search: str | None = Field(default=None, max_length=200)
    city: str | None = Field(default=None, max_length=100)
    diet: DietType | None = None
    # FastAPI's query dependency handling expects a concrete default here;
    # default_factory can arrive as Pydantic's internal sentinel in newer
    # FastAPI/Pydantic combinations when the field is omitted from the query.
    exclude_allergens: list[str] = Field(default=[], max_length=50)
    spice_level: int | None = Field(default=None, ge=0, le=5)
    max_price: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    max_eta: int | None = Field(default=None, gt=0, le=240)
    page: int = Field(default=1, ge=1)
    limit: int = Field(default=20, ge=1, le=100)
