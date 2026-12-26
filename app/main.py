import secrets
from datetime import datetime, timedelta, timezone

from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, Depends
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from core.security import get_current_user, hash_api_token
from config import settings
from db import engine, get_db
from models.token import ApiToken
from models.user import Profile, User

@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await engine.dispose()

app = FastAPI(
    title="Twiggy Commerce API",
    lifespan=lifespan
)

class EvalTokenRequest(BaseModel):
    diet: Literal["veg", "nonveg", "jain", "eggetarian"]
    allergens: list[str] = Field(default_factory=list)
    city: str = Field(min_length=1)
    budget: int = Field(gt=0)

    @field_validator("city")
    @classmethod
    def normalize_city(cls, city: str) -> str:
        city = city.strip()
        if not city:
            raise ValueError("City cannot be empty")
        return city

    @field_validator("allergens")
    @classmethod
    def normalize_allergens(cls, allergens: list[str]) -> list[str]:
        return [
            allergen.strip().lower()
            for allergen in allergens
            if allergen.strip()
        ]

@app.get("/health")
async def health():
    return {"status": "healthy"}

@app.post("/api/eval/token")
async def create_eval_token(
    payload: EvalTokenRequest,
    db: AsyncSession = Depends(get_db)
) -> dict[str, str]:
    token = f"eval_{secrets.token_urlsafe(32)}"
    user = User(auth_provider="evaluation")
    db.add(user)
    await db.flush()

    db.add(
        Profile(
            user_id=user.id,
            diet=payload.diet,
            allergens=payload.allergens,
            city=payload.city,
            default_budget=payload.budget * 100
        )
    )
    db.add(
        ApiToken(
            user_id=user.id,
            token_hash=hash_api_token(token),
            expires_at=datetime.now(timezone.utc)
            + timedelta(seconds=settings.EVAL_TOKEN_TTL_SECONDS)
        )
    )
    await db.commit()
    return {"token": token}

@app.get("/api/auth/me")
async def auth_me(
    user: User = Depends(get_current_user)
) -> dict[str, str | None]:
    return {
        "id": str(user.id),
        "email": user.email,
        "auth_provider": user.auth_provider
    }

@app.get("/ready")
async def readiness(
    db: AsyncSession = Depends(get_db)
):

    await db.execute(text("SELECT 1"))
    return {
        "status": "ready",
        "db": "connected"
    }