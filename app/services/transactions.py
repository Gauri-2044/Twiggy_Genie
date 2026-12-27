from contextlib import asynccontextmanager
from typing import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession


@asynccontextmanager
async def commit_or_rollback(db: AsyncSession) -> AsyncIterator[None]:
    try:
        yield
        await db.commit()
    except BaseException:
        await db.rollback()
        raise
