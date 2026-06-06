"""Database models (SQLModel tables)."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlmodel import Field, SQLModel


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    email: str = Field(index=True, unique=True)
    hashed_password: str
    plan: str = Field(default="free")  # "free" | "pro"
    stripe_customer_id: str | None = None
    stripe_subscription_id: str | None = Field(default=None, index=True)
    created_at: datetime = Field(default_factory=_utcnow)


class Bookmark(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    # Tenant key: every bookmark belongs to exactly one user. ALL bookmark
    # queries filter on this to enforce isolation between tenants.
    user_id: int = Field(index=True, foreign_key="user.id")
    url: str
    title: str | None = None
    created_at: datetime = Field(default_factory=_utcnow)
