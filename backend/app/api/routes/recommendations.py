"""Recommendation, cross-brand comparison, save and feedback endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.api.deps import CurrentUser, DbSession
from app.models import Recommendation, RecommendationFeedback, SavedRecommendation
from app.schemas import CompareRequest, FeedbackRequest, RecommendationRequest
from app.services.fit_reference import fit_label
from app.services.recommendation_service import compare_brands, run_recommendation

router = APIRouter(tags=["recommendations"])


def _latest_feedback(record: Recommendation) -> str | None:
    if not record.feedback:
        return None
    latest = max(record.feedback, key=lambda item: item.id)
    return latest.verdict


def serialize_recommendation(record: Recommendation, saved: bool) -> dict:
    return {
        "id": record.id,
        "created_at": record.created_at,
        "brand_id": record.brand_id,
        "brand_name": record.brand.name if record.brand else "",
        "category_id": record.category_id,
        "category_name": record.category.name if record.category else "",
        "product_id": record.product_id,
        "recommended_size": record.recommended_size,
        "recommended_fit": record.recommended_fit,
        "recommended_fit_label": fit_label(record.recommended_fit),
        "compatibility_score": record.compatibility_score,
        "confidence": record.confidence,
        "confidence_label": record.confidence_label,
        "data_quality": record.data_quality,
        "explanation": record.explanation,
        "saved": saved,
        "feedback": _latest_feedback(record),
        "result": record.result_payload,
    }


def _saved_ids(db, user_id: int) -> set[int]:
    return set(
        db.scalars(
            select(SavedRecommendation.recommendation_id).where(
                SavedRecommendation.user_id == user_id
            )
        ).all()
    )


def _own_record(db, user, recommendation_id: int) -> Recommendation:
    record = db.get(Recommendation, recommendation_id)
    if record is None or record.user_id != user.id:
        raise HTTPException(status_code=404, detail="Recommendation not found.")
    return record


@router.post("/recommendations")
def create_recommendation(
    payload: RecommendationRequest, user: CurrentUser, db: DbSession
) -> dict:
    return run_recommendation(
        db,
        user,
        brand_id=payload.brand_id,
        brand_slug=payload.brand_slug,
        category_id=payload.category_id,
        category_slug=payload.category_slug,
        fit_type=payload.fit_type,
        preferred_fit_override=payload.preferred_fit,
        save=payload.save,
    )


@router.get("/recommendations")
def list_recommendations(user: CurrentUser, db: DbSession, limit: int = 12) -> list[dict]:
    records = db.scalars(
        select(Recommendation)
        .where(Recommendation.user_id == user.id)
        .order_by(Recommendation.created_at.desc(), Recommendation.id.desc())
        .limit(max(1, min(limit, 100)))
    ).all()
    saved = _saved_ids(db, user.id)
    return [serialize_recommendation(record, record.id in saved) for record in records]


@router.get("/recommendations/{recommendation_id}")
def get_recommendation(recommendation_id: int, user: CurrentUser, db: DbSession) -> dict:
    record = _own_record(db, user, recommendation_id)
    saved = db.scalar(
        select(SavedRecommendation).where(
            SavedRecommendation.user_id == user.id,
            SavedRecommendation.recommendation_id == record.id,
        )
    )
    return serialize_recommendation(record, saved is not None)


@router.delete("/recommendations/{recommendation_id}", status_code=204)
def delete_recommendation(recommendation_id: int, user: CurrentUser, db: DbSession) -> Response:
    record = _own_record(db, user, recommendation_id)
    db.delete(record)
    db.commit()
    return Response(status_code=204)


@router.post("/recommendations/{recommendation_id}/feedback")
def add_feedback(
    recommendation_id: int, payload: FeedbackRequest, user: CurrentUser, db: DbSession
) -> dict:
    record = _own_record(db, user, recommendation_id)
    feedback = RecommendationFeedback(
        recommendation_id=record.id, user_id=user.id, verdict=payload.verdict, notes=payload.notes
    )
    db.add(feedback)
    db.commit()
    db.refresh(feedback)
    return {
        "id": feedback.id,
        "recommendation_id": record.id,
        "verdict": feedback.verdict,
        "notes": feedback.notes,
        "created_at": feedback.created_at,
    }


@router.post("/recommendations/{recommendation_id}/save")
def toggle_save(recommendation_id: int, user: CurrentUser, db: DbSession) -> dict:
    record = _own_record(db, user, recommendation_id)
    existing = db.scalar(
        select(SavedRecommendation).where(
            SavedRecommendation.user_id == user.id,
            SavedRecommendation.recommendation_id == record.id,
        )
    )
    if existing is not None:
        db.delete(existing)
        db.commit()
        return {"saved": False}

    db.add(
        SavedRecommendation(
            user_id=user.id,
            recommendation_id=record.id,
            label=f"{record.recommended_size} · {fit_label(record.recommended_fit)}",
        )
    )
    try:
        db.commit()
    except IntegrityError as exc:  # pragma: no cover
        db.rollback()
        raise HTTPException(status_code=409, detail="Already saved.") from exc
    return {"saved": True}


@router.post("/compare")
def compare(payload: CompareRequest, user: CurrentUser, db: DbSession) -> dict:
    return compare_brands(
        db,
        user,
        brand_ids=payload.brand_ids,
        category_id=payload.category_id,
        category_slug=payload.category_slug,
        preferred_fit_override=payload.preferred_fit,
        current_brand_id=payload.current_brand_id,
        current_size=payload.current_size,
        current_fit_experience=payload.current_fit_experience,
    )
