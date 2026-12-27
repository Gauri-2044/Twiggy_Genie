import secrets
from datetime import datetime, timedelta, timezone

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from core.security import hash_api_token
from db import get_db
from models.token import ApiToken
from models.profile import Profile
from models.user import User
from schemas.eval import EvalTokenRequest


async def create_eval_token(
    payload: EvalTokenRequest,
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    token = f"eval_{secrets.token_urlsafe(32)}"
    user = User(auth_provider="evaluation")
    db.add(user)
    await db.flush()

    db.add(
        Profile(
            id=user.id,
            diet=payload.diet,
            allergens=payload.allergens,
            city=payload.city,
            default_budget=payload.budget,
        )
    )
    db.add(
        ApiToken(
            user_id=user.id,
            token_hash=hash_api_token(token),
            expires_at=datetime.now(timezone.utc)
            + timedelta(seconds=settings.EVAL_TOKEN_TTL_SECONDS),
        )
    )
    await db.commit()
    return {"token": token}
