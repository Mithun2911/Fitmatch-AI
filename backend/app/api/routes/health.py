"""Health and metadata endpoints."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter
from sqlalchemy import func, select

from app import __version__
from app.config import settings
from app.database import engine
from app.models import Brand, BrandSizeChart, ClothingCategory

router = APIRouter(tags=["system"])


@router.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "app": settings.app_name,
        "version": __version__,
        "environment": settings.environment,
        "database": engine.dialect.name,
        "time": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/meta")
def meta() -> dict:
    from app.database import SessionLocal

    with SessionLocal() as db:
        return {
            "app_name": settings.app_name,
            "version": __version__,
            "brands": db.scalar(select(func.count(Brand.id))) or 0,
            "categories": db.scalar(select(func.count(ClothingCategory.id))) or 0,
            "size_chart_rows": db.scalar(select(func.count(BrandSizeChart.id))) or 0,
            "default_unit": "in",
            "supported_units": ["in", "cm"],
            "engine": "explainable measurement matching (no machine learning)",
        }
