"""FastAPI application assembly."""

from __future__ import annotations

from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI

from .auth import router as auth_router
from .billing import router as billing_router
from .bookmarks import router as bookmarks_router
from .db import init_db


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    init_db()
    yield


app = FastAPI(
    title="linkvault",
    version="0.1.0",
    description="Multi-tenant bookmarks SaaS API: JWT auth, per-user isolation, Stripe tiers.",
    lifespan=lifespan,
)


@app.get("/health", tags=["health"])
def health() -> dict:
    return {"status": "ok"}


app.include_router(auth_router)
app.include_router(bookmarks_router)
app.include_router(billing_router)
