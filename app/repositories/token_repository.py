from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.token import ApiToken


async def create_token(db: AsyncSession, token: ApiToken) -> ApiToken:
    db.add(token)
    await db.flush()
    return token


async def get_active_token(
    db: AsyncSession,
    user_id: UUID,
    token_hash: str,
) -> ApiToken | None:
    return await db.scalar(
        select(ApiToken).where(
            ApiToken.user_id == user_id,
            ApiToken.token_hash == token_hash,
            ApiToken.revoked_at.is_(None),
            ApiToken.expires_at > datetime.now(timezone.utc),
        )
    )
