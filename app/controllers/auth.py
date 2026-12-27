from fastapi import Depends

from core.security import get_current_user
from models.user import User


async def auth_me(
    user: User = Depends(get_current_user),
) -> dict[str, str | None]:
    return {
        "id": str(user.id),
        "email": user.email,
        "auth_provider": user.auth_provider,
    }
