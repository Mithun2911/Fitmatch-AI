"""Unit handling.

The database stores centimetres only. Input may arrive in inches or
centimetres; output is rendered in the unit the user prefers.
"""

from __future__ import annotations

CM_PER_INCH = 2.54

#: Valid ranges (in cm) used by request validation. Wide enough to accept every
#: real body, narrow enough to catch unit mistakes (e.g. 38 entered as cm).
LIMITS_CM: dict[str, tuple[float, float]] = {
    "chest_cm": (50.0, 200.0),
    "waist_cm": (40.0, 200.0),
    "hip_cm": (40.0, 210.0),
    "shoulder_cm": (25.0, 80.0),
    "neck_cm": (20.0, 70.0),
    "sleeve_cm": (30.0, 110.0),
    "height_cm": (100.0, 250.0),
    "weight_kg": (25.0, 300.0),
}

FIELD_LABELS = {
    "chest_cm": "Chest",
    "waist_cm": "Waist",
    "hip_cm": "Hip",
    "shoulder_cm": "Shoulder",
    "neck_cm": "Neck",
    "sleeve_cm": "Sleeve",
    "height_cm": "Height",
    "weight_kg": "Weight",
}

#: Weight and height are not lengths in the same sense; weight is always kg.
NON_LENGTH_FIELDS = {"weight_kg"}


def normalise_unit(unit: str | None) -> str:
    return "cm" if (unit or "").strip().lower() in {"cm", "centimetre", "centimeter"} else "in"


def to_cm(value: float, unit: str) -> float:
    """Convert a user-supplied measurement to centimetres."""
    return float(value) * CM_PER_INCH if normalise_unit(unit) == "in" else float(value)


def from_cm(value: float, unit: str) -> float:
    """Convert a stored centimetre value into the requested unit."""
    return float(value) / CM_PER_INCH if normalise_unit(unit) == "in" else float(value)


def round_value(value: float, digits: int = 2) -> float:
    return round(float(value) + 0.0, digits)


def convert_fields(values_cm: dict[str, float | None], unit: str) -> dict[str, float | None]:
    """Render a dict of stored measurements in ``unit`` (weight always kg)."""
    rendered: dict[str, float | None] = {}
    for key, value in values_cm.items():
        if value is None:
            rendered[key] = None
        elif key in NON_LENGTH_FIELDS:
            rendered[key] = round_value(value, 1)
        else:
            rendered[key] = round_value(from_cm(value, unit), 2)
    return rendered


def format_measure(value_cm: float | None, unit: str, field: str = "") -> str:
    """Human-readable measurement, e.g. ``"96.5 cm"`` or ``"38 in"``."""
    if value_cm is None:
        return "—"
    if field in NON_LENGTH_FIELDS:
        return f"{value_cm:.1f} kg"
    converted = round_value(from_cm(value_cm, unit), 1)
    suffix = "cm" if normalise_unit(unit) == "cm" else "in"
    return f"{converted:g} {suffix}"
