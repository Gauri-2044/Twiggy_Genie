from decimal import Decimal
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from models.profile import Profile
from repositories.profile_repository import (
    create_profile as repository_create_profile,
)
from repositories.profile_repository import (
    get_profile as repository_get_profile,
)
from repositories.profile_repository import (
    update_profile as repository_update_profile,
)
from schemas.profile import ProfileCreate, ProfileUpdate
from services.errors import InvalidResourceData, ResourceNotFound
from services.transactions import commit_or_rollback

SUPPORTED_CITIES = (
    "Bengaluru",
    "Chennai",
    "Delhi",
    "Hyderabad",
    "Mumbai",
    "Pune",
)
_CITY_NAMES = {city.casefold(): city for city in SUPPORTED_CITIES}


def canonical_city(city: str) -> str:
    canonical = _CITY_NAMES.get(city.strip().casefold())
    if canonical is None:
        raise InvalidResourceData(
            f"Unsupported city. Supported cities: {', '.join(SUPPORTED_CITIES)}"
        )
    return canonical


async def get_profile(db: AsyncSession, user_id: UUID) -> Profile:
    profile = await repository_get_profile(db, user_id)
    if profile is None:
        raise ResourceNotFound("Profile not found")
    return profile


async def update_profile(
    db: AsyncSession,
    user_id: UUID,
    payload: ProfileUpdate,
) -> Profile:
    values = payload.model_dump(exclude_unset=True)
    if "city" in values:
        values["city"] = canonical_city(values["city"])
    changes = ProfileUpdate.model_validate(values)

    async with commit_or_rollback(db):
        profile = await repository_get_profile(db, user_id)
        if profile is None:
            required = {"full_name", "city", "diet"}
            missing = required - changes.model_fields_set
            if missing:
                raise InvalidResourceData(
                    "A profile must be initialized with full_name, city, and diet"
                )
            create_values = changes.model_dump(exclude_unset=True)
            create_values.setdefault("allergens", [])
            create_values.setdefault("default_budget", Decimal("500.00"))
            profile = await repository_create_profile(
                db,
                user_id,
                ProfileCreate.model_validate(create_values),
            )
        else:
            profile = await repository_update_profile(db, user_id, changes)
            if profile is None:
                raise ResourceNotFound("Profile not found")
    return profile
