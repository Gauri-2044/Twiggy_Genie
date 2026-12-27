from uuid import UUID

from sqlalchemy import select
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from models.address import Address
from schemas.address import AddressCreate, AddressUpdate


async def list_addresses(db: AsyncSession, user_id: UUID) -> list[Address]:
    result = await db.scalars(
        select(Address)
        .where(Address.user_id == user_id)
        .order_by(Address.is_default.desc(), Address.created_at.desc(), Address.id)
    )
    return list(result)


async def get_address(
    db: AsyncSession,
    user_id: UUID,
    address_id: UUID,
) -> Address | None:
    return await db.scalar(
        select(Address).where(
            Address.id == address_id,
            Address.user_id == user_id,
        )
    )


async def create_address(
    db: AsyncSession,
    user_id: UUID,
    payload: AddressCreate,
) -> Address:
    address = Address(user_id=user_id, **payload.model_dump())
    db.add(address)
    await db.flush()
    return address


async def update_address(
    db: AsyncSession,
    user_id: UUID,
    address_id: UUID,
    payload: AddressUpdate,
) -> Address | None:
    address = await get_address(db, user_id, address_id)
    if address is None:
        return None
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(address, field, value)
    await db.flush()
    return address


async def delete_address(
    db: AsyncSession,
    user_id: UUID,
    address_id: UUID,
) -> bool:
    address = await get_address(db, user_id, address_id)
    if address is None:
        return False
    await db.delete(address)
    await db.flush()
    return True


async def set_default_address(
    db: AsyncSession,
    user_id: UUID,
    address_id: UUID,
) -> None:
    await db.execute(
        update(Address)
        .where(Address.user_id == user_id)
        .values(is_default=False)
    )
    await db.execute(
        update(Address)
        .where(
            Address.user_id == user_id,
            Address.id == address_id,
        )
        .values(is_default=True)
    )
    await db.flush()
