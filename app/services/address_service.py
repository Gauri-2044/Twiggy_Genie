from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from models.address import Address
from repositories.address_repository import (
    create_address as repository_create_address,
)
from repositories.address_repository import (
    delete_address as repository_delete_address,
)
from repositories.address_repository import (
    get_address as repository_get_address,
)
from repositories.address_repository import (
    list_addresses as repository_list_addresses,
)
from repositories.address_repository import (
    update_address as repository_update_address,
)
from repositories.address_repository import set_default_address
from repositories.user_repository import lock_user_for_update
from schemas.address import AddressCreate, AddressUpdate
from services.errors import ResourceNotFound
from services.profile_service import canonical_city
from services.transactions import commit_or_rollback


async def list_addresses(db: AsyncSession, user_id: UUID) -> list[Address]:
    return await repository_list_addresses(db, user_id)


async def create_address(
    db: AsyncSession,
    user_id: UUID,
    payload: AddressCreate,
) -> Address:
    values = payload.model_dump()
    values["city"] = canonical_city(values["city"])
    address_payload = AddressCreate.model_validate(values)

    async with commit_or_rollback(db):
        await lock_user_for_update(db, user_id)
        addresses = await repository_list_addresses(db, user_id)
        address = await repository_create_address(
            db,
            user_id,
            address_payload,
        )
        if address_payload.is_default or not addresses:
            await set_default_address(db, user_id, address.id)
            address.is_default = True
    return address


async def update_address(
    db: AsyncSession,
    user_id: UUID,
    address_id: UUID,
    payload: AddressUpdate,
) -> Address:
    values = payload.model_dump(exclude_unset=True)
    if "city" in values:
        values["city"] = canonical_city(values["city"])
    address_payload = AddressUpdate.model_validate(values)

    async with commit_or_rollback(db):
        await lock_user_for_update(db, user_id)
        address = await repository_update_address(
            db,
            user_id,
            address_id,
            address_payload,
        )
        if address is None:
            raise ResourceNotFound("Address not found")
        if address_payload.is_default is True:
            await set_default_address(db, user_id, address.id)
            address.is_default = True
    return address


async def delete_address(
    db: AsyncSession,
    user_id: UUID,
    address_id: UUID,
) -> None:
    async with commit_or_rollback(db):
        await lock_user_for_update(db, user_id)
        address = await repository_get_address(db, user_id, address_id)
        if address is None:
            raise ResourceNotFound("Address not found")
        was_default = address.is_default
        deleted = await repository_delete_address(db, user_id, address_id)
        if not deleted:
            raise ResourceNotFound("Address not found")
        if was_default:
            remaining = await repository_list_addresses(db, user_id)
            if remaining:
                await set_default_address(db, user_id, remaining[0].id)
                remaining[0].is_default = True
