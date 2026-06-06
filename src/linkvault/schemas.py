"""Request/response schemas (decoupled from the DB models)."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, HttpUrl


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)  # bcrypt input limit


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: EmailStr
    plan: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class BookmarkCreate(BaseModel):
    url: HttpUrl
    title: str | None = None


class BookmarkRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    url: str
    title: str | None
    created_at: datetime
