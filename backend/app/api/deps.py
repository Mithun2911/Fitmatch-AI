"""Shared FastAPI dependencies: current user, admin guard, catalog lookups."""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import TokenError, decode_access_token
from app.database import get_db
from app.models import Brand, ClothingCategory, User

bearer_scheme = HTTPBearer(auto_error=False)

DbSession = Annotated[Session, Depends(get_db)]


def get_current_user(
    db: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)] = None,
) -> User:
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sign in to continue.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        payload = decode_access_token(credentials.credentials)
    except TokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    try:
        user_id = int(payload["sub"])
    except (KeyError, TypeError, ValueError) as exc:
        raise HTTPException(status_code=401, detail="Invalid session token.") from exc

    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=401, detail="This account no longer exists.")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_admin(user: CurrentUser) -> User:
    if not user.is_admin:
        raise HTTPException(status_code=403, detail="Administrator access is required.")
    return user


AdminUser = Annotated[User, Depends(require_admin)]


def resolve_brand(db: Session, brand_id: int | None = None, brand_slug: str | None = None) -> Brand:
    brand: Brand | None = None
    if brand_id is not None:
        brand = db.get(Brand, brand_id)
    elif brand_slug:
        brand = db.scalar(select(Brand).where(Brand.slug == brand_slug.strip().lower()))
    if brand is None:
        raise HTTPException(status_code=404, detail="Brand not found.")
    return brand


def resolve_category(
    db: Session, category_id: int | None = None, category_slug: str | None = None
) -> ClothingCategory:
    category: ClothingCategory | None = None
    if category_id is not None:
        category = db.get(ClothingCategory, category_id)
    elif category_slug:
        category = db.scalar(
            select(ClothingCategory).where(ClothingCategory.slug == category_slug.strip().lower())
        )
    if category is None:
        raise HTTPException(status_code=404, detail="Clothing category not found.")
    return category
