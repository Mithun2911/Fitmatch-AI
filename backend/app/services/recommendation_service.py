"""Orchestration between the database and the pure recommendation engine."""

from __future__ import annotations

from typing import Sequence

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import resolve_brand, resolve_category
from app.models import (
    Brand,
    BrandSizeChart,
    ClothingCategory,
    Recommendation,
    SavedBrand,
    User,
    UserFitPreference,
    UserMeasurements,
)
from app.services.engine import (
    DISCLAIMER,
    BodySnapshot,
    ChartRow,
    estimate_body_from_chart,
    recommend,
)
from app.services.fit_reference import fit_label, normalise_fit_key

#: The measurements a usable profile is built from (see engine.BodySnapshot).
CORE_BODY_FIELDS = ("chest_cm", "shoulder_cm", "waist_cm", "height_cm")


# --------------------------------------------------------------------------- #
# Inputs
# --------------------------------------------------------------------------- #
def body_from_user(db: Session, user: User) -> BodySnapshot:
    measurements = db.scalar(
        select(UserMeasurements).where(UserMeasurements.user_id == user.id)
    )
    if measurements is None:
        return BodySnapshot(preferred_fit=preferred_fit_for(db, user))
    return BodySnapshot(
        chest_cm=measurements.chest_cm,
        shoulder_cm=measurements.shoulder_cm,
        waist_cm=measurements.waist_cm,
        hip_cm=measurements.hip_cm,
        neck_cm=measurements.neck_cm,
        sleeve_cm=measurements.sleeve_cm,
        height_cm=measurements.height_cm,
        weight_kg=measurements.weight_kg,
        preferred_fit=preferred_fit_for(db, user),
    )


def preferred_fit_for(db: Session, user: User) -> str:
    preference = db.scalar(
        select(UserFitPreference).where(UserFitPreference.user_id == user.id)
    )
    return normalise_fit_key(preference.preferred_fit if preference else "regular")


def preferred_ease_for(db: Session, user: User) -> float | None:
    preference = db.scalar(
        select(UserFitPreference).where(UserFitPreference.user_id == user.id)
    )
    return preference.preferred_ease_cm if preference else None


def fetch_chart_rows(
    db: Session,
    brand_id: int,
    category_id: int,
    gender: str = "men",
    fit_type: str | None = None,
) -> list[ChartRow]:
    statement = (
        select(BrandSizeChart)
        .where(
            BrandSizeChart.brand_id == brand_id,
            BrandSizeChart.category_id == category_id,
            BrandSizeChart.gender.in_([gender, "unisex"]),
        )
        .order_by(BrandSizeChart.size_order, BrandSizeChart.size_label)
    )
    if fit_type:
        statement = statement.where(BrandSizeChart.fit_type == normalise_fit_key(fit_type))
    rows = db.scalars(statement).all()
    return [ChartRow.from_orm(row) for row in rows]


def prior_for(
    db: Session, user: User, brand_id: int, category_id: int
) -> dict | None:
    saved = db.scalar(
        select(SavedBrand).where(
            SavedBrand.user_id == user.id,
            SavedBrand.brand_id == brand_id,
            SavedBrand.category_id == category_id,
        )
    )
    if saved is None or not saved.current_size:
        return None
    return {
        "size_label": saved.current_size,
        "fit_experience": saved.fit_experience or "comfortable",
    }


def _require_usable_body(body: BodySnapshot) -> None:
    if not body.chest_cm and not body.shoulder_cm:
        raise HTTPException(
            status_code=400,
            detail=(
                "Add at least your chest measurement before asking for a recommendation — "
                "FitMatch compares garment measurements to your body, so it needs something "
                "to compare against."
            ),
        )


def _empty_message(category: ClothingCategory, brand: Brand, gender: str) -> str:
    if gender not in {"men", "unisex"}:
        return (
            f"Women's size charts are not loaded yet. The database supports them, but "
            f"{brand.name} has no verified women's measurements for {category.name}."
        )
    return (
        f"No {category.name.lower()} measurements are stored for {brand.name} yet. "
        "Try another brand or category, or ask an admin to add the size chart."
    )


# --------------------------------------------------------------------------- #
# Single recommendation
# --------------------------------------------------------------------------- #
def run_recommendation(
    db: Session,
    user: User,
    *,
    brand_id: int | None = None,
    brand_slug: str | None = None,
    category_id: int | None = None,
    category_slug: str | None = None,
    fit_type: str | None = None,
    preferred_fit_override: str | None = None,
    save: bool = True,
) -> dict:
    brand = resolve_brand(db, brand_id, brand_slug)
    category = resolve_category(db, category_id, category_slug)

    body = body_from_user(db, user)
    _require_usable_body(body)

    preferred = normalise_fit_key(preferred_fit_override or body.preferred_fit)
    body.preferred_fit = preferred

    rows = fetch_chart_rows(db, brand.id, category.id, user.gender, fit_type)
    if not rows:
        return {
            "brand": {"id": brand.id, "name": brand.name, "slug": brand.slug},
            "category": {"id": category.id, "name": category.name, "slug": category.slug},
            "preferred_fit": preferred,
            "preferred_fit_label": fit_label(preferred),
            "recommendation_id": None,
            "result": {
                "data_available": False,
                "message": _empty_message(category, brand, user.gender),
                "disclaimer": DISCLAIMER,
            },
        }

    payload = recommend(
        rows=rows,
        body=body,
        category_slug=category.slug,
        category_name=category.name,
        preferred_fit=preferred,
        preferred_ease_cm=preferred_ease_for(db, user),
        unit=user.preferred_unit,
        prior=prior_for(db, user, brand.id, category.id),
    )
    payload["brand"] = {"id": brand.id, "name": brand.name, "slug": brand.slug}
    payload["category"] = {"id": category.id, "name": category.name, "slug": category.slug}
    payload["preferred_fit"] = preferred
    payload["preferred_fit_label"] = fit_label(preferred)

    recommendation_id = None
    if save and payload.get("data_available"):
        record = Recommendation(
            user_id=user.id,
            brand_id=brand.id,
            category_id=category.id,
            recommended_size=payload["recommended_size"],
            recommended_fit=payload["recommended_fit"],
            compatibility_score=payload["compatibility_score"],
            confidence=payload["confidence"],
            confidence_label=payload["confidence_label"],
            data_quality=payload["data_quality"],
            explanation=payload["explanation"],
            result_payload=payload,
            input_payload={
                "preferred_fit": preferred,
                "fit_type_filter": fit_type,
                "unit": user.preferred_unit,
                "body": payload.get("body"),
                "measurement_snapshot": {
                    "chest_cm": body.chest_cm,
                    "shoulder_cm": body.shoulder_cm,
                    "waist_cm": body.waist_cm,
                    "height_cm": body.height_cm,
                },
            },
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        recommendation_id = record.id
        payload["recommendation_id"] = recommendation_id

    return {
        "brand": {"id": brand.id, "name": brand.name, "slug": brand.slug},
        "category": {"id": category.id, "name": category.name, "slug": category.slug},
        "preferred_fit": preferred,
        "preferred_fit_label": fit_label(preferred),
        "recommendation_id": recommendation_id,
        "result": payload,
    }


# --------------------------------------------------------------------------- #
# Cross-brand comparison
# --------------------------------------------------------------------------- #
def compare_brands(
    db: Session,
    user: User,
    *,
    brand_ids: Sequence[int],
    category_id: int | None = None,
    category_slug: str | None = None,
    preferred_fit_override: str | None = None,
    current_brand_id: int | None = None,
    current_size: str | None = None,
    current_fit_experience: str | None = None,
) -> dict:
    if not brand_ids:
        raise HTTPException(status_code=400, detail="Choose at least one brand to compare.")

    category = resolve_category(db, category_id, category_slug)
    brands: list[Brand] = []
    for brand_id in dict.fromkeys(brand_ids):
        brands.append(resolve_brand(db, brand_id, None))

    preferred = normalise_fit_key(preferred_fit_override or preferred_fit_for(db, user))
    body = body_from_user(db, user)
    body_source = "profile"
    current: dict | None = None

    # Fall back to deriving body estimates from the size the user already wears.
    if not body.chest_cm and current_brand_id and current_size:
        current_rows = fetch_chart_rows(db, current_brand_id, category.id, user.gender)
        match = next(
            (row for row in current_rows if row.size_label.upper() == current_size.upper()),
            None,
        )
        if match is not None:
            estimate = estimate_body_from_chart(match, category.slug, match.fit_type)
            body = BodySnapshot(
                chest_cm=estimate["chest_cm"],
                shoulder_cm=estimate["shoulder_cm"],
                waist_cm=estimate["waist_cm"],
                hip_cm=None,
                height_cm=None,
                preferred_fit=preferred,
                estimated=True,
            )
            body_source = "current_size"

    _require_usable_body(body)
    body.preferred_fit = preferred

    if current_brand_id:
        current_brand = resolve_brand(db, current_brand_id, None)
        current = {
            "brand_id": current_brand.id,
            "brand_name": current_brand.name,
            "size": current_size,
            "fit_experience": current_fit_experience,
        }

    results: list[dict] = []
    for brand in brands:
        rows = fetch_chart_rows(db, brand.id, category.id, user.gender)
        base = {"brand_id": brand.id, "brand_name": brand.name, "brand_slug": brand.slug}
        if not rows:
            results.append(
                {
                    **base,
                    "data_available": False,
                    "message": _empty_message(category, brand, user.gender),
                }
            )
            continue

        payload = recommend(
            rows=rows,
            body=body,
            category_slug=category.slug,
            category_name=category.name,
            preferred_fit=preferred,
            preferred_ease_cm=preferred_ease_for(db, user),
            unit=user.preferred_unit,
            prior=prior_for(db, user, brand.id, category.id),
        )
        results.append(
            {
                **base,
                "data_available": True,
                "recommended_size": payload["recommended_size"],
                "recommended_fit": payload["recommended_fit"],
                "recommended_fit_label": payload["recommended_fit_label"],
                "compatibility_score": payload["compatibility_score"],
                "score_percent": payload["score_percent"],
                "confidence": payload["confidence"],
                "confidence_label": payload["confidence_label"],
                "data_quality": payload["data_quality"],
                "chart_row_id": payload.get("chart_row_id"),
                "chest_ease_cm": payload.get("measurements", {}).get("chest", {}).get("difference_cm"),
                "garment_chest_cm": payload.get("measurements", {}).get("chest", {}).get("garment_cm"),
                "explanation": payload["explanation"],
                "reason_short": (payload.get("explanation_lines") or [""])[0],
            }
        )

    available = [item for item in results if item.get("data_available")]
    best = max(available, key=lambda item: item["compatibility_score"]) if available else None

    return {
        "category": {"id": category.id, "name": category.name, "slug": category.slug},
        "preferred_fit": preferred,
        "preferred_fit_label": fit_label(preferred),
        "body_source": body_source,
        "measurements_estimated": body.estimated,
        "body": {
            "chest_cm": body.chest_cm,
            "shoulder_cm": body.shoulder_cm,
            "waist_cm": body.waist_cm,
            "height_cm": body.height_cm,
        },
        "current": current,
        "results": results,
        "best_match_brand_id": best["brand_id"] if best else None,
        "best_match_brand_name": best["brand_name"] if best else None,
        "data_available": bool(available),
        "message": None if available else (
            "None of the selected brands has measurements for this category yet."
        ),
        "disclaimer": DISCLAIMER,
    }
