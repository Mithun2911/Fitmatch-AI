"""Measurement reads/writes, unit conversion and measurement history."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import CurrentUser, DbSession
from app.models import MeasurementHistory, User, UserMeasurements
from app.schemas import MeasurementHistoryItem, MeasurementInput, MeasurementResponse
from app.services.units import (
    FIELD_LABELS,
    LIMITS_CM,
    NON_LENGTH_FIELDS,
    convert_fields,
    normalise_unit,
    round_value,
    to_cm,
)

router = APIRouter(prefix="/measurements", tags=["measurements"])

#: API field name -> model column.
FIELD_MAP = {
    "chest": "chest_cm",
    "shoulder": "shoulder_cm",
    "waist": "waist_cm",
    "hip": "hip_cm",
    "neck": "neck_cm",
    "sleeve": "sleeve_cm",
    "height": "height_cm",
    "weight": "weight_kg",
}

COLUMNS = tuple(FIELD_MAP.values())


def get_or_create_measurements(db: Session, user: User) -> UserMeasurements:
    measurements = db.scalar(select(UserMeasurements).where(UserMeasurements.user_id == user.id))
    if measurements is None:
        measurements = UserMeasurements(user_id=user.id)
        db.add(measurements)
        db.flush()
    return measurements


def current_values_cm(measurements: UserMeasurements) -> dict[str, float | None]:
    return {column: getattr(measurements, column) for column in COLUMNS}


def completeness(values: dict[str, float | None]) -> tuple[float, list[str]]:
    core = ("chest_cm", "shoulder_cm", "waist_cm", "height_cm")
    present = sum(1 for key in core if values.get(key))
    missing = [FIELD_LABELS[key] for key in core if not values.get(key)]
    return round(present / len(core), 2), missing


def build_response(measurements: UserMeasurements, unit: str) -> MeasurementResponse:
    unit = normalise_unit(unit)
    values_cm = current_values_cm(measurements)
    score, missing = completeness(values_cm)
    return MeasurementResponse(
        unit=unit,
        values=convert_fields(values_cm, unit),
        values_cm={key: (round_value(value, 1) if value is not None else None)
                   for key, value in values_cm.items()},
        completeness=score,
        missing=missing,
        updated_at=measurements.updated_at,
    )


@router.get("", response_model=MeasurementResponse)
def read_measurements(user: CurrentUser, db: DbSession) -> MeasurementResponse:
    measurements = get_or_create_measurements(db, user)
    db.commit()
    return build_response(measurements, user.preferred_unit)


@router.put("", response_model=MeasurementResponse)
def save_measurements(
    payload: MeasurementInput, user: CurrentUser, db: DbSession
) -> MeasurementResponse:
    unit = normalise_unit(payload.unit or user.preferred_unit)
    measurements = get_or_create_measurements(db, user)

    supplied = payload.model_dump(exclude_unset=True, exclude={"unit"})
    changed = False

    for field_name, value in supplied.items():
        column = FIELD_MAP.get(field_name)
        if column is None:
            continue
        if value is None:
            # ``null`` clears a measurement the user wants removed.
            if getattr(measurements, column) is not None:
                setattr(measurements, column, None)
                changed = True
            continue

        ready_cm = float(value) if column in NON_LENGTH_FIELDS else to_cm(float(value), unit)
        low, high = LIMITS_CM[column]
        if not (low <= ready_cm <= high):
            label = FIELD_LABELS[column]
            shown = f"{value:g} {unit}"
            raise HTTPException(
                status_code=422,
                detail=(
                    f"{label} of {shown} looks out of range "
                    f"({round(low / 2.54, 1)}–{round(high / 2.54, 1)} in / "
                    f"{round(low, 1)}–{round(high, 1)} cm). Check the unit you selected."
                ),
            )
        if getattr(measurements, column) != round(ready_cm, 2):
            setattr(measurements, column, round(ready_cm, 2))
            changed = True

    if changed:
        measurements.updated_at = datetime.utcnow()
        db.add(
            MeasurementHistory(
                user_id=user.id,
                source="manual",
                **{column: getattr(measurements, column) for column in COLUMNS},
            )
        )

    db.commit()
    db.refresh(measurements)
    return build_response(measurements, unit)


@router.get("/history", response_model=list[MeasurementHistoryItem])
def measurement_history(
    user: CurrentUser, db: DbSession, limit: int = 20
) -> list[MeasurementHistoryItem]:
    unit = normalise_unit(user.preferred_unit)
    rows = db.scalars(
        select(MeasurementHistory)
        .where(MeasurementHistory.user_id == user.id)
        .order_by(MeasurementHistory.recorded_at.desc(), MeasurementHistory.id.desc())
        .limit(max(1, min(limit, 100)))
    ).all()
    return [
        MeasurementHistoryItem(
            id=row.id,
            recorded_at=row.recorded_at,
            source=row.source,
            values=convert_fields({column: getattr(row, column) for column in COLUMNS}, unit),
        )
        for row in rows
    ]
