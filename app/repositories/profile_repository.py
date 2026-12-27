from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from models.profile import Profile
from schemas.profile import ProfileCreate, ProfileUpdate


async def get_profile(db: AsyncSession, user_id: UUID) -> Profile | None:
    return await db.get(Profile, user_id)


async def create_profile(
    db: AsyncSession,
    user_id: UUID,
    payload: ProfileCreate,
) -> Profile:
    profile = Profile(id=user_id, **payload.model_dump())
    db.add(profile)
    await db.flush()
    return profile


async def update_profile(
    db: AsyncSession,
    user_id: UUID,
    payload: ProfileUpdate,
) -> Profile | None:
    profile = await get_profile(db, user_id)
    if profile is None:
        return None
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(profile, field, value)
    await db.flush()
    return profile
