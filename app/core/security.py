############# TOKEN HANDLING AND AUTHENTICATION #############

import hashlib
from datetime import datetime, timezone
from uuid import UUID

import httpx
from fastapi import Depends, HTTPException
from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials
)
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from db import get_db
from models.token import ApiToken
from models.user import User

security = HTTPBearer(auto_error=False)

#generate a hash of the api token to store in the database for MCP auth
def hash_api_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()

async def resolve_current_user(
    token: str,
    db: AsyncSession
) -> User:
    if token.startswith("eval_"):
        result = await db.execute(
            select(User)
            .join(ApiToken, ApiToken.user_id == User.id)
            .where(
                ApiToken.token_hash == hash_api_token(token),
                ApiToken.revoked_at.is_(None),
                ApiToken.expires_at > datetime.now(timezone.utc)
            )
        )
        user = result.scalar_one_or_none()
        if user is None:
            raise HTTPException(
                status_code=401,
                detail="Invalid or expired token"
            )
        return user

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(
                f"{settings.SUPABASE_URL.rstrip('/')}/auth/v1/user",
                headers={
                    "apikey": settings.SUPABASE_KEY,
                    "Authorization": f"Bearer {token}"
                }
            )
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=503,
            detail="Authentication service unavailable"
        ) from exc

    if response.status_code in (401, 403):
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )
    if response.status_code != 200:
        raise HTTPException(
            status_code=503,
            detail="Authentication service unavailable"
        )

    try:
        identity = response.json()
        user_id = UUID(identity["id"])
        email = identity.get("email")
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        raise HTTPException(
            status_code=401,
            detail="Invalid user identity"
        ) from exc

    user = await db.get(User, user_id)
    if user is None:
        user = User(
            id=user_id,
            email=email,
            auth_provider="supabase"
        )
        db.add(user)
        try:
            await db.commit()
        except IntegrityError as exc:
            await db.rollback()
            raise HTTPException(
                status_code=409,
                detail="Could not synchronize authenticated user"
            ) from exc
        await db.refresh(user)

    return user

async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> User:

    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required"
        )

    return await resolve_current_user(credentials.credentials, db)

def verify_api_token(token: str, db: AsyncSession) -> bool:
    if not token.startswith("eval_"):
        return False

    result = db.execute(
        select(ApiToken)
        .where(
            ApiToken.token_hash == hash_api_token(token),
            ApiToken.revoked_at.is_(None),
            ApiToken.expires_at > datetime.now(timezone.utc)
        )
    )
    api_token = result.scalar_one_or_none()
    return api_token is not None