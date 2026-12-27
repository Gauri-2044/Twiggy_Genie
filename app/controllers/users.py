from uuid import UUID

from fastapi import Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from core.security import get_current_user
from db import get_db
from models.user import User
from schemas.address import AddressCreate, AddressResponse, AddressUpdate
from schemas.profile import ProfileResponse, ProfileUpdate
from services import address_service, profile_service
from services.errors import InvalidResourceData, ResourceNotFound


def _raise_service_error(error: InvalidResourceData | ResourceNotFound) -> None:
    if isinstance(error, ResourceNotFound):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
    raise HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        detail=str(error),
    ) from error


async def get_profile(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ProfileResponse:
    try:
        profile = await profile_service.get_profile(db, user.id)
    except (InvalidResourceData, ResourceNotFound) as error:
        _raise_service_error(error)
    return ProfileResponse.model_validate(profile)


async def update_profile(
    payload: ProfileUpdate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ProfileResponse:
    try:
        profile = await profile_service.update_profile(db, user.id, payload)
    except (InvalidResourceData, ResourceNotFound) as error:
        _raise_service_error(error)
    return ProfileResponse.model_validate(profile)


async def get_addresses(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[AddressResponse]:
    addresses = await address_service.list_addresses(db, user.id)
    return [AddressResponse.model_validate(address) for address in addresses]


async def add_address(
    payload: AddressCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> AddressResponse:
    try:
        address = await address_service.create_address(db, user.id, payload)
    except (InvalidResourceData, ResourceNotFound) as error:
        _raise_service_error(error)
    return AddressResponse.model_validate(address)


async def update_address(
    id: UUID,
    payload: AddressUpdate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> AddressResponse:
    try:
        address = await address_service.update_address(db, user.id, id, payload)
    except (InvalidResourceData, ResourceNotFound) as error:
        _raise_service_error(error)
    return AddressResponse.model_validate(address)


async def remove_address(
    id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Response:
    try:
        await address_service.delete_address(db, user.id, id)
    except (InvalidResourceData, ResourceNotFound) as error:
        _raise_service_error(error)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
