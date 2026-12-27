from typing import NoReturn

from fastapi import HTTPException, status

from services.errors import InvalidResourceData, ResourceNotFound, ServiceConflict


def raise_service_error(error: Exception) -> None:
    if isinstance(error, ResourceNotFound):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    if isinstance(error, ServiceConflict):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
    if isinstance(error, InvalidResourceData):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(error)) from error
    raise error


def not_implemented() -> NoReturn:
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="This feature requires an agent provider and conversation storage configuration.",
    )
