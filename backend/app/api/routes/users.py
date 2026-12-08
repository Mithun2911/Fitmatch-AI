"""User profile, fit preference, saved brands and the dashboard summary."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.api.deps import CurrentUser, DbSession
from app.api.routes.measurements import build_response, get_or_create_measurements
from app.models import (
    Brand,
    ClothingCategory,
    Recommendation,
    RecommendationFeedback,
    SavedBrand,
    User,
    UserFitPreference,
)
from app.schemas import (
    FitPreferenceInput,
    FitPreferenceResponse,
    ProfileUpdate,
    SavedBrandInput,
    SavedBrandResponse,
    UserResponse,
)
from app.services.fit_reference import fit_label, normalise_fit_key

router = APIRouter(prefix="/users", tags=["users"])


def get_or_create_preference(db, user: User) -> UserFitPreference:
    preference = db.scalar(
        select(UserFitPreference).where(UserFitPreference.user_id == user.id)
    )
    if preference is None:
        preference = UserFitPreference(user_id=user.id, preferred_fit="regular")
        db.add(preference)
        db.flush()
    return preference


def preference_response(preference: UserFitPreference) -> FitPreferenceResponse:
    return FitPreferenceResponse(
        preferred_fit=preference.preferred_fit,
        preferred_fit_label=fit_label(preference.preferred_fit),
        preferred_ease_cm=preference.preferred_ease_cm,
        updated_at=preference.updated_at,
    )


def saved_brand_response(saved: SavedBrand) -> SavedBrandResponse:
    return SavedBrandResponse(
        id=saved.id,
        brand_id=saved.brand_id,
        brand_name=saved.brand.name if saved.brand else f"Brand #{saved.brand_id}",
        category_id=saved.category_id,
        category_name=saved.category.name if saved.category else None,
        current_size=saved.current_size,
        fit_experience=saved.fit_experience,
    )


@router.get("/me", response_model=UserResponse)
def read_profile(user: CurrentUser) -> UserResponse:
    return UserResponse.model_validate(user)


@router.put("/me", response_model=UserResponse)
def update_profile(payload: ProfileUpdate, user: CurrentUser, db: DbSession) -> UserResponse:
    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        if field == "preferred_unit" and value is None:
            continue
        setattr(user, field, value.strip() if isinstance(value, str) else value)
    db.commit()
    db.refresh(user)
    return UserResponse.model_validate(user)


@router.get("/me/fit-preference", response_model=FitPreferenceResponse)
def read_fit_preference(user: CurrentUser, db: DbSession) -> FitPreferenceResponse:
    preference = get_or_create_preference(db, user)
    db.commit()
    return preference_response(preference)


@router.put("/me/fit-preference", response_model=FitPreferenceResponse)
def update_fit_preference(
    payload: FitPreferenceInput, user: CurrentUser, db: DbSession
) -> FitPreferenceResponse:
    preference = get_or_create_preference(db, user)
    preference.preferred_fit = normalise_fit_key(payload.preferred_fit)
    preference.preferred_ease_cm = payload.preferred_ease_cm
    db.commit()
    db.refresh(preference)
    return preference_response(preference)


@router.get("/me/saved-brands", response_model=list[SavedBrandResponse])
def list_saved_brands(user: CurrentUser, db: DbSession) -> list[SavedBrandResponse]:
    saved = db.scalars(
        select(SavedBrand).where(SavedBrand.user_id == user.id).order_by(SavedBrand.id)
    ).all()
    return [saved_brand_response(item) for item in saved]


@router.post("/me/saved-brands", response_model=SavedBrandResponse, status_code=201)
def save_brand(payload: SavedBrandInput, user: CurrentUser, db: DbSession) -> SavedBrandResponse:
    brand = db.get(Brand, payload.brand_id)
    if brand is None:
        raise HTTPException(status_code=404, detail="Brand not found.")
    if payload.category_id is not None and db.get(ClothingCategory, payload.category_id) is None:
        raise HTTPException(status_code=404, detail="Clothing category not found.")

    existing = db.scalar(
        select(SavedBrand).where(
            SavedBrand.user_id == user.id,
            SavedBrand.brand_id == payload.brand_id,
            SavedBrand.category_id == payload.category_id,
        )
    )
    if existing is not None:
        existing.current_size = payload.current_size
        existing.fit_experience = payload.fit_experience
        db.commit()
        db.refresh(existing)
        return saved_brand_response(existing)

    saved = SavedBrand(
        user_id=user.id,
        brand_id=payload.brand_id,
        category_id=payload.category_id,
        current_size=payload.current_size,
        fit_experience=payload.fit_experience,
    )
    db.add(saved)
    try:
        db.commit()
    except IntegrityError as exc:  # pragma: no cover - race on the unique constraint
        db.rollback()
        raise HTTPException(status_code=409, detail="This brand is already saved.") from exc
    db.refresh(saved)
    return saved_brand_response(saved)


@router.delete("/me/saved-brands/{saved_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_saved_brand(saved_id: int, user: CurrentUser, db: DbSession) -> Response:
    saved = db.scalar(
        select(SavedBrand).where(SavedBrand.id == saved_id, SavedBrand.user_id == user.id)
    )
    if saved is None:
        raise HTTPException(status_code=404, detail="Saved brand not found.")
    db.delete(saved)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me/dashboard")
def dashboard(user: CurrentUser, db: DbSession) -> dict:
    measurements = get_or_create_measurements(db, user)
    preference = get_or_create_preference(db, user)
    db.commit()
    db.refresh(measurements)
    db.refresh(preference)

    measurement_payload = build_response(measurements, user.preferred_unit)
    saved = db.scalars(
        select(SavedBrand).where(SavedBrand.user_id == user.id).order_by(SavedBrand.id)
    ).all()
    recent = db.scalars(
        select(Recommendation)
        .where(Recommendation.user_id == user.id)
        .order_by(Recommendation.created_at.desc(), Recommendation.id.desc())
        .limit(5)
    ).all()

    recommendation_count = db.scalar(
        select(func.count(Recommendation.id)).where(Recommendation.user_id == user.id)
    ) or 0
    feedback_count = db.scalar(
        select(func.count(RecommendationFeedback.id)).where(
            RecommendationFeedback.user_id == user.id
        )
    ) or 0

    measurement_score = measurement_payload.completeness
    has_recommendation = int(recommendation_count) > 0
    steps = [
        {
            "key": "measurements",
            "label": "Add your body measurements",
            "done": measurement_score >= 0.5,
            "detail": f"{int(measurement_score * 100)}% of the core measurements saved",
        },
        {
            "key": "measurements_complete",
            "label": "Complete the measurement set",
            "done": measurement_score >= 1.0,
            "detail": "Chest, shoulder, waist and height all filled in",
        },
        {
            "key": "recommendation",
            "label": "Get your first size recommendation",
            "done": has_recommendation,
            "detail": f"Preferred fit: {fit_label(preference.preferred_fit).lower()}",
        },
        {
            "key": "saved_brand",
            "label": "Save a brand you already wear",
            "done": len(saved) > 0,
            "detail": "Gives FitMatch a reference point",
        },
    ]
    percent = int(
        round(
            100
            * (
                measurement_score * 0.6
                + (0.2 if has_recommendation else 0)
                + (0.2 if saved else 0)
            )
        )
    )

    return {
        "user": UserResponse.model_validate(user).model_dump(),
        "measurements": measurement_payload.model_dump(),
        "fit_preference": preference_response(preference).model_dump(),
        "saved_brands": [saved_brand_response(item).model_dump() for item in saved],
        "recent_recommendations": [
            {
                "id": record.id,
                "created_at": record.created_at,
                "brand_name": record.brand.name if record.brand else "",
                "category_name": record.category.name if record.category else "",
                "recommended_size": record.recommended_size,
                "recommended_fit": record.recommended_fit,
                "compatibility_score": record.compatibility_score,
                "confidence": record.confidence,
                "confidence_label": record.confidence_label,
                "data_quality": record.data_quality,
            }
            for record in recent
        ],
        "stats": {
            "recommendations": int(recommendation_count),
            "saved_brands": len(saved),
            "feedback": int(feedback_count),
        },
        "profile_completion": {"percent": min(percent, 100), "steps": steps},
    }
