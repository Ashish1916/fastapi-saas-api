"""Bookmarks CRUD — every query is scoped to the authenticated user (tenant isolation),
and the free tier is capped at a configurable number of bookmarks."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status
from sqlmodel import func, select

from .config import settings
from .deps import CurrentUser, SessionDep
from .models import Bookmark
from .schemas import BookmarkCreate, BookmarkRead

router = APIRouter(prefix="/bookmarks", tags=["bookmarks"])


@router.get("", response_model=list[BookmarkRead])
def list_bookmarks(user: CurrentUser, session: SessionDep) -> list[Bookmark]:
    return session.exec(
        select(Bookmark)
        .where(Bookmark.user_id == user.id)
        .order_by(Bookmark.created_at.desc())
    ).all()


@router.post("", response_model=BookmarkRead, status_code=status.HTTP_201_CREATED)
def create_bookmark(
    payload: BookmarkCreate, user: CurrentUser, session: SessionDep
) -> Bookmark:
    if user.plan == "free":
        count = session.exec(
            select(func.count()).select_from(Bookmark).where(Bookmark.user_id == user.id)
        ).one()
        if count >= settings.free_tier_bookmark_limit:
            raise HTTPException(
                status_code=status.HTTP_402_PAYMENT_REQUIRED,
                detail=(
                    f"free tier is limited to {settings.free_tier_bookmark_limit} "
                    "bookmarks; upgrade to pro for unlimited"
                ),
            )
    bookmark = Bookmark(user_id=user.id, url=str(payload.url), title=payload.title)
    session.add(bookmark)
    session.commit()
    session.refresh(bookmark)
    return bookmark


@router.delete("/{bookmark_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_bookmark(bookmark_id: int, user: CurrentUser, session: SessionDep) -> None:
    bookmark = session.get(Bookmark, bookmark_id)
    # 404 (not 403) for another tenant's row — don't reveal that the id exists
    if bookmark is None or bookmark.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="bookmark not found")
    session.delete(bookmark)
    session.commit()
