from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from db import engine, get_db
from config import settings
from routes import load_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await engine.dispose()

app = FastAPI(
    title="Twiggy Commerce API",
    lifespan=lifespan
)

cors_origins = [
    origin.strip()
    for origin in settings.CORS_ALLOWED_ORIGINS.split(",")
    if origin.strip()
]

# The Vite development and preview servers use separate origins from FastAPI.
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept"],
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
