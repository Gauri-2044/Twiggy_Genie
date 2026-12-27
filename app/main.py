from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from db import engine, get_db
from routes import load_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await engine.dispose()

app = FastAPI(
    title="Twiggy Commerce API",
    lifespan=lifespan
)

#Import and include routes
for route_module in (
    "auth",
    "profiles",
    "restaurants",
    "dishes",
    "carts",
    "orders",
    "favorites",
    "agents",
    "eval",
):
    app.include_router(load_router(route_module))

@app.get("/health")
async def health():
    return {"status": "healthy"}

@app.get("/ready")
async def readiness(
    db: AsyncSession = Depends(get_db)
):

    await db.execute(text("SELECT 1"))
    return {
        "status": "ready",
        "db": "connected"
    }