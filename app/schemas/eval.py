from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class EvalTokenRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    diet: Literal["veg", "nonveg", "jain", "eggetarian"]
    allergens: list[str] = Field(default_factory=list)
    city: str = Field(min_length=1, max_length=100)
    budget: int = Field(gt=0)

    @field_validator("allergens")
    @classmethod
    def normalize_allergens(cls, allergens: list[str]) -> list[str]:
        return [allergen.strip().lower() for allergen in allergens if allergen.strip()]


class EvalTokenResponse(BaseModel):
    token: str
