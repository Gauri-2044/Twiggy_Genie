from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from models.profile import DietType


class ProfileBase(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    full_name: str = Field(min_length=2, max_length=100)
    phone: str | None = Field(default=None, max_length=20)
    city: str = Field(min_length=2, max_length=100)
    diet: DietType
    allergens: list[str] = Field(default_factory=list)
    default_budget: Decimal = Field(
        default=Decimal("500.00"),
        gt=0,
        max_digits=10,
        decimal_places=2,
    )

    @field_validator("allergens")
    @classmethod
    def normalize_allergens(cls, allergens: list[str]) -> list[str]:
        return [allergen.strip().lower() for allergen in allergens if allergen.strip()]


class ProfileCreate(ProfileBase):
    pass


class ProfileUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    full_name: str | None = Field(default=None, min_length=2, max_length=100)
    phone: str | None = Field(default=None, max_length=20)
    city: str | None = Field(default=None, min_length=2, max_length=100)
    diet: DietType | None = None
    allergens: list[str] | None = None
    default_budget: Decimal | None = Field(
        default=None,
        gt=0,
        max_digits=10,
        decimal_places=2,
    )

    @field_validator("allergens")
    @classmethod
    def normalize_allergens(
        cls,
        allergens: list[str] | None,
    ) -> list[str] | None:
        if allergens is None:
            return None
        return [allergen.strip().lower() for allergen in allergens if allergen.strip()]

    @model_validator(mode="after")
    def reject_null_for_required_fields(self) -> "ProfileUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one profile field must be provided")
        required_fields = {
            "full_name",
            "city",
            "diet",
            "allergens",
            "default_budget",
        }
        for field_name in required_fields & self.model_fields_set:
            if getattr(self, field_name) is None:
                raise ValueError(f"{field_name} cannot be null")
        return self


class ProfileResponse(ProfileBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)