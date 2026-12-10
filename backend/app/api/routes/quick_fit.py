"""Public, signup-free size check.

No token, no profile, no stored data: take two body numbers and a brand, read
that brand's stored chart rows, and return the answer with its evidence.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.api.deps import DbSession, resolve_brand, resolve_category
from app.schemas import QuickFitRequest
from app.services.engine import BodySnapshot
from app.services.quick_fit import quick_fit_answer
from app.services.recommendation_service import fetch_chart_rows
from app.services.units import to_cm

router = APIRouter(tags=["quick fit"])

DEFAULT_CATEGORY_SLUG = "t-shirts"


@router.post("/quick-fit")
def quick_fit(payload: QuickFitRequest, db: DbSession) -> dict:
    brand = resolve_brand(db, payload.brand_id, payload.brand_slug)

    if payload.category_id is None and not (payload.category_slug or "").strip():
        category = resolve_category(db, None, DEFAULT_CATEGORY_SLUG)
    else:
        category = resolve_category(db, payload.category_id, payload.category_slug)

    if payload.gender != "men":
        raise HTTPException(
            status_code=400,
            detail=(
                "Only men's charts are loaded. The database supports women's charts, "
                "but no women's measurements are stored yet — so this check will not "
                "substitute men's numbers."
            ),
        )

    body = BodySnapshot(
        chest_cm=to_cm(payload.chest, payload.unit),
        waist_cm=to_cm(payload.waist, payload.unit) if payload.waist else None,
        preferred_fit="regular",
    )

    rows = fetch_chart_rows(db, brand.id, category.id, payload.gender)
    return quick_fit_answer(
        brand={"id": brand.id, "name": brand.name, "slug": brand.slug},
        category={"id": category.id, "name": category.name, "slug": category.slug},
        rows=rows,
        body=body,
        unit=payload.unit,
    )
