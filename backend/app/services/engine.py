"""The FitMatch recommendation engine.

Pure functions over plain data structures: no database access, no randomness.
Given a body profile and the finished-garment measurements of a brand's size
chart, it scores every size/fit combination and returns the best one with an
explanation, alternatives and a confidence indicator.

How a score is built
--------------------
For each scored dimension we compute the *ease* (garment measurement minus
body measurement), look that up against the tolerance band of the user's
preferred fit, and turn it into a 0–1 compatibility value. The dimension scores
are combined with category-specific weights. Dimensions whose data is missing
are dropped and their weight is redistributed across the remaining ones — and
the confidence indicator drops accordingly.

Nothing here is a probability. ``confidence`` describes how much trustworthy
data supports the recommendation, and the API says so explicitly.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Iterable, Sequence

from app.services.fit_reference import (
    CATEGORY_EASE_OFFSET,
    CATEGORY_LENGTH_FACTOR,
    CATEGORY_WEIGHTS,
    CHEST_EASE,
    DEFAULT_WEIGHTS,
    FIT_LABELS,
    PRIOR_BONUS,
    SHOULDER_EASE,
    WAIST_EASE,
    LENGTH_FIT_OFFSET,
    FitBand,
    fit_affinity,
    fit_label,
    normalise_fit_key,
)

DIMENSION_LABELS = {
    "chest": "Chest",
    "shoulder": "Shoulder",
    "waist": "Waist",
    "length": "Length",
    "fit": "Fit preference",
}

QUALITY_FACTOR = {"verified": 1.0, "illustrative_sample": 0.82, "unavailable": 0.55}
QUALITY_RANK = {"verified": 0, "illustrative_sample": 1, "unavailable": 2}

CORE_BODY_FIELDS = ("chest_cm", "shoulder_cm", "waist_cm", "height_cm")

DISCLAIMER = (
    "FitMatch compares finished garment measurements with your body measurements. "
    "Scores are a transparent measurement match, and confidence describes the "
    "quality of the underlying data — not the probability that a garment will fit."
)


# --------------------------------------------------------------------------- #
# Value objects
# --------------------------------------------------------------------------- #
@dataclass
class BodySnapshot:
    """Body measurements in centimetres. Any field may be missing."""

    chest_cm: float | None = None
    shoulder_cm: float | None = None
    waist_cm: float | None = None
    hip_cm: float | None = None
    neck_cm: float | None = None
    sleeve_cm: float | None = None
    height_cm: float | None = None
    weight_kg: float | None = None
    preferred_fit: str = "regular"
    estimated: bool = False

    def completeness(self) -> float:
        present = sum(1 for name in CORE_BODY_FIELDS if getattr(self, name))
        return present / len(CORE_BODY_FIELDS)

    def missing(self) -> list[str]:
        return [name for name in CORE_BODY_FIELDS if not getattr(self, name)]


@dataclass
class ChartRow:
    """One finished-garment measurement row from a brand size chart."""

    id: int | None
    size_label: str
    fit_type: str
    chest_cm: float | None = None
    waist_cm: float | None = None
    shoulder_cm: float | None = None
    sleeve_cm: float | None = None
    garment_length_cm: float | None = None
    size_order: int = 0
    data_quality: str = "illustrative_sample"
    source_url: str | None = None
    verified_at: Any = None

    @classmethod
    def from_orm(cls, row: Any) -> "ChartRow":
        return cls(
            id=getattr(row, "id", None),
            size_label=getattr(row, "size_label", ""),
            fit_type=normalise_fit_key(getattr(row, "fit_type", None)),
            chest_cm=getattr(row, "chest_cm", None),
            waist_cm=getattr(row, "waist_cm", None),
            shoulder_cm=getattr(row, "shoulder_cm", None),
            sleeve_cm=getattr(row, "sleeve_cm", None),
            garment_length_cm=getattr(row, "garment_length_cm", None),
            size_order=getattr(row, "size_order", 0) or 0,
            data_quality=getattr(row, "data_quality", "illustrative_sample"),
            source_url=getattr(row, "source_url", None),
            verified_at=getattr(row, "verified_at", None),
        )


@dataclass
class Candidate:
    row: ChartRow
    score: float
    confidence: int
    confidence_label: str
    components: dict[str, dict]
    applied_weight: float
    covered_weight: float
    estimated_fit: str
    measurements: dict[str, dict]
    prior_note: str | None = None

    @property
    def size_label(self) -> str:
        return self.row.size_label

    @property
    def fit_type(self) -> str:
        return self.row.fit_type


# --------------------------------------------------------------------------- #
# Math helpers
# --------------------------------------------------------------------------- #
def band_score(value: float, band: FitBand, softness: float = 0.62) -> float:
    """Map an ease value to 0–1. Full marks inside the band, decaying outside.

    The decay is a Gaussian around the band edge, so a garment 1 cm outside the
    range is barely penalised while one 15 cm outside it scores near zero.
    """
    if band.lo <= value <= band.hi:
        half = max(band.ideal - band.lo, band.hi - band.ideal, 0.5)
        deviation = abs(value - band.ideal) / half
        return round(1.0 - 0.12 * min(deviation, 1.0), 4)
    distance = (band.lo - value) if value < band.lo else (value - band.hi)
    width = max(band.hi - band.lo, 4.0)
    sigma = max(width * softness, 2.5)
    return round(max(0.0, 0.88 * math.exp(-(distance ** 2) / (2 * sigma ** 2))), 4)


def _shifted_band(table: dict[str, FitBand], fit: str, offset: float,
                  ideal_override: float | None = None) -> FitBand:
    band = table.get(normalise_fit_key(fit), table["regular"])
    lo, ideal, hi = band.lo + offset, band.ideal + offset, band.hi + offset
    if ideal_override is not None:
        delta = float(ideal_override) - ideal
        lo, ideal, hi = lo + delta, ideal + delta, hi + delta
    return FitBand(lo, ideal, hi)


def expected_garment_length(body: BodySnapshot, category_slug: str, fit: str) -> float | None:
    """Heuristic target body length for a top, from height and fit.

    Only used when the user has not supplied a length preference; it is a
    starting reference (height × category factor), not a brand measurement.
    """
    if not body.height_cm:
        return None
    factor = CATEGORY_LENGTH_FACTOR.get(category_slug, 0.405)
    return round(body.height_cm * factor + LENGTH_FIT_OFFSET.get(normalise_fit_key(fit), 0.0), 1)


def classify_fit_from_ease(ease_cm: float | None, category_slug: str = "t-shirts") -> str | None:
    """Translate an achieved chest ease back into the fit it resembles."""
    if ease_cm is None:
        return None
    offset = CATEGORY_EASE_OFFSET.get(category_slug, 0.0)
    nearest, best_delta = "regular", float("inf")
    for key, band in CHEST_EASE.items():
        delta = abs(ease_cm - (band.ideal + offset))
        if delta < best_delta:
            nearest, best_delta = key, delta
    return nearest


#: Sample data can never produce a very high confidence number, no matter how
#: well the measurements line up — the numbers themselves are unverified.
QUALITY_CEILING = {"verified": 98, "illustrative_sample": 88, "unavailable": 65}


def _confidence(score: float, data_quality: str, coverage: float, completeness: float) -> tuple[int, str]:
    """Blend the measurement match with how much trustworthy data supports it.

    ``coverage`` is the share of the weighted dimensions that could actually be
    compared; ``completeness`` is how much of the user's profile is filled in.
    Both must be good for the number to climb: a perfect chest match on an
    otherwise empty profile is not a confident answer.
    """
    data_factor = QUALITY_FACTOR.get(data_quality, 0.7)
    balance = math.sqrt(max(0.0, min(coverage, 1.0)) * max(0.0, min(completeness, 1.0)))
    quality = 0.5 * data_factor + 0.5 * balance
    raw = (
        100.0
        * (0.62 * max(0.0, min(score, 1.0)) + 0.38 * quality)
        * (0.75 + 0.25 * max(0.0, min(completeness, 1.0)))
    )
    ceiling = float(QUALITY_CEILING.get(data_quality, 85))
    value = int(round(max(15.0, min(ceiling, raw))))
    label = "high" if value >= 80 else "moderate" if value >= 60 else "low"
    return value, label


# --------------------------------------------------------------------------- #
# Candidate evaluation
# --------------------------------------------------------------------------- #
def evaluate_candidate(
    row: ChartRow,
    body: BodySnapshot,
    category_slug: str,
    preferred_fit: str | None = None,
    preferred_ease_cm: float | None = None,
) -> Candidate:
    preferred = normalise_fit_key(preferred_fit or body.preferred_fit)
    weights = CATEGORY_WEIGHTS.get(category_slug, DEFAULT_WEIGHTS)
    offset = CATEGORY_EASE_OFFSET.get(category_slug, 0.0)

    components: dict[str, dict] = {}
    measurements: dict[str, dict] = {}

    def record(key: str, score: float, **extra: Any) -> None:
        components[key] = {
            "key": key,
            "label": DIMENSION_LABELS[key],
            "score": round(score, 4),
            "configured_weight": weights[key],
            **extra,
        }

    # --- chest -------------------------------------------------------------
    if row.chest_cm and body.chest_cm:
        ease = row.chest_cm - body.chest_cm
        band = _shifted_band(CHEST_EASE, preferred, offset, preferred_ease_cm)
        score = band_score(ease, band)
        measurements["chest"] = {
            "body_cm": round(body.chest_cm, 1),
            "garment_cm": round(row.chest_cm, 1),
            "difference_cm": round(ease, 1),
            "band_cm": band.as_dict(),
        }
        record("chest", score, difference_cm=round(ease, 1), band_cm=band.as_dict())

    # --- shoulder ----------------------------------------------------------
    if row.shoulder_cm and body.shoulder_cm:
        ease = row.shoulder_cm - body.shoulder_cm
        band = _shifted_band(SHOULDER_EASE, preferred, 0.0)
        score = band_score(ease, band)
        measurements["shoulder"] = {
            "body_cm": round(body.shoulder_cm, 1),
            "garment_cm": round(row.shoulder_cm, 1),
            "difference_cm": round(ease, 1),
            "band_cm": band.as_dict(),
        }
        record("shoulder", score, difference_cm=round(ease, 1), band_cm=band.as_dict())

    # --- waist -------------------------------------------------------------
    if row.waist_cm and body.waist_cm:
        ease = row.waist_cm - body.waist_cm
        band = _shifted_band(WAIST_EASE, preferred, offset)
        score = band_score(ease, band)
        measurements["waist"] = {
            "body_cm": round(body.waist_cm, 1),
            "garment_cm": round(row.waist_cm, 1),
            "difference_cm": round(ease, 1),
            "band_cm": band.as_dict(),
        }
        record("waist", score, difference_cm=round(ease, 1), band_cm=band.as_dict())

    # --- length ------------------------------------------------------------
    target_length = expected_garment_length(body, category_slug, preferred)
    if row.garment_length_cm and target_length:
        delta = row.garment_length_cm - target_length
        score = band_score(delta, FitBand(-3.0, 0.0, 3.0))
        measurements["length"] = {
            "body_cm": target_length,
            "garment_cm": round(row.garment_length_cm, 1),
            "difference_cm": round(delta, 1),
            "band_cm": FitBand(-3.0, 0.0, 3.0).as_dict(),
        }
        record("length", score, difference_cm=round(delta, 1),
               band_cm=FitBand(-3.0, 0.0, 3.0).as_dict())

    # --- declared fit vs preference ---------------------------------------
    affinity = fit_affinity(row.fit_type, preferred)
    record("fit", affinity, declared_fit=row.fit_type, preferred_fit=preferred)

    total_weight = sum(weights.values()) or 1.0
    covered = sum(weights[key] for key in components)
    score = (
        sum(components[key]["score"] * weights[key] for key in components) / covered
        if covered
        else 0.0
    )

    # What the achieved ease actually reads as. If it lands inside the band of the
    # garment's own declared fit, the label is consistent and we keep it; only
    # when the ease contradicts the label do we report a different fit.
    chest_ease = (
        (row.chest_cm - body.chest_cm) if (row.chest_cm and body.chest_cm) else None
    )
    estimated_fit = row.fit_type
    if chest_ease is not None:
        declared_band = _shifted_band(CHEST_EASE, row.fit_type, offset)
        if not (declared_band.lo <= chest_ease <= declared_band.hi):
            estimated_fit = classify_fit_from_ease(chest_ease, category_slug) or row.fit_type

    coverage = covered / total_weight
    confidence, label = _confidence(score, row.data_quality, coverage, body.completeness())

    return Candidate(
        row=row,
        score=round(score, 4),
        confidence=confidence,
        confidence_label=label,
        components=components,
        applied_weight=round(covered, 4),
        covered_weight=coverage,
        estimated_fit=estimated_fit,
        measurements=measurements,
    )


# --------------------------------------------------------------------------- #
# Ranking and presentation
# --------------------------------------------------------------------------- #
def _sort_key(candidate: Candidate) -> tuple:
    return (
        -candidate.score,
        QUALITY_RANK.get(candidate.row.data_quality, 3),
        abs(candidate.measurements.get("chest", {}).get("difference_cm", 0.0)),
    )


def _candidate_payload(candidate: Candidate) -> dict:
    def garment(key: str) -> float | None:
        return candidate.measurements.get(key, {}).get("garment_cm")

    return {
        "size": candidate.size_label,
        "fit": candidate.fit_type,
        "fit_label": fit_label(candidate.fit_type),
        "score": candidate.score,
        "score_percent": int(round(candidate.score * 100)),
        "confidence": candidate.confidence,
        "confidence_label": candidate.confidence_label,
        "estimated_fit_label": fit_label(candidate.estimated_fit),
        "data_quality": candidate.row.data_quality,
        "chart_row_id": candidate.row.id,
        "garment_chest_cm": garment("chest"),
        "garment_shoulder_cm": garment("shoulder"),
        "garment_waist_cm": garment("waist"),
        "garment_length_cm": garment("length"),
        "chest_ease_cm": candidate.measurements.get("chest", {}).get("difference_cm"),
    }


def _explain(
    best: Candidate,
    body: BodySnapshot,
    preferred_fit: str,
    unit: str,
    prior: dict | None,
    alternatives: list[dict],
) -> list[str]:
    from app.services.units import from_cm  # local import avoids a cycle

    def human(value_cm: float, digits: int = 1) -> str:
        converted = from_cm(value_cm, unit)
        suffix = "cm" if unit == "cm" else "in"
        return f"{round(converted, digits):g} {suffix}"

    lines: list[str] = []
    preferred_label = fit_label(preferred_fit)
    chest = best.measurements.get("chest")
    if chest:
        band = chest["band_cm"]
        lines.append(
            f"Your chest measures {human(chest['body_cm'])}. Size {best.size_label} measures "
            f"{human(chest['garment_cm'])} around the chest, which is "
            f"{human(chest['difference_cm'])} of ease — inside the {human(band['lo'])}–"
            f"{human(band['hi'])} range used for {preferred_label}."
        )

    shoulder = best.measurements.get("shoulder")
    if shoulder:
        relation = "just outside" if shoulder["difference_cm"] >= 0 else "slightly inside"
        lines.append(
            f"Its shoulder is {human(shoulder['garment_cm'])} against your "
            f"{human(shoulder['body_cm'])}, landing {relation} your shoulder line."
        )

    waist = best.measurements.get("waist")
    if waist:
        if waist["difference_cm"] < 0:
            lines.append(
                f"The waist is {human(abs(waist['difference_cm']))} narrower than your "
                f"measurement, so it relies on the fabric's stretch."
            )
        else:
            lines.append(
                f"At the waist it leaves {human(waist['difference_cm'])} of room."
            )

    length = best.measurements.get("length")
    if length:
        lines.append(
            f"Body length is {human(length['garment_cm'])}, about "
            f"{human(abs(length['difference_cm']))} "
            f"{'longer' if length['difference_cm'] >= 0 else 'shorter'} than the "
            f"typical length for your height in this category."
        )

    if best.row.fit_type != normalise_fit_key(preferred_fit):
        lines.append(
            f"This garment is labelled {fit_label(best.row.fit_type)}, which is the "
            f"closest available cut to your {preferred_label} preference."
        )
    else:
        lines.append(f"It is cut as {fit_label(best.row.fit_type)}, matching your preference.")

    if prior and prior.get("note"):
        lines.append(prior["note"])

    if best.row.data_quality == "illustrative_sample":
        lines.append(
            "Heads-up: these measurements are illustrative sample data, not an official "
            "brand size chart — use the size as a starting point."
        )
    elif best.row.data_quality == "verified" and best.row.source_url:
        lines.append("These measurements come from a source marked as verified.")

    if alternatives:
        closer = next((a for a in alternatives if a["direction"] == "tighter"), None)
        roomier = next((a for a in alternatives if a["direction"] == "looser"), None)
        parts = []
        if closer:
            parts.append(f"size {closer['size']} for a closer fit")
        if roomier:
            parts.append(f"size {roomier['size']} for more room")
        if parts:
            lines.append(f"If you want a different appearance, try {' or '.join(parts)}.")

    return lines


def recommend(
    rows: Sequence[ChartRow],
    body: BodySnapshot,
    category_slug: str,
    category_name: str,
    preferred_fit: str | None = None,
    preferred_ease_cm: float | None = None,
    unit: str = "in",
    prior: dict | None = None,
) -> dict:
    """Score every row and return the full recommendation payload."""
    if not rows:
        return {
            "data_available": False,
            "message": (
                "No garment measurements are stored for this brand and category yet. "
                "Pick another combination, or ask an admin to add the size chart."
            ),
            "disclaimer": DISCLAIMER,
        }

    preferred = normalise_fit_key(preferred_fit or body.preferred_fit)
    candidates = [
        evaluate_candidate(row, body, category_slug, preferred, preferred_ease_cm)
        for row in rows
    ]

    # A reference-size nudge: if the user already wears a size comfortably at
    # this brand, give that exact size a small bonus. Never enough to override
    # a clearly better measurement match.
    prior_note = None
    if prior and prior.get("size_label"):
        bonus = PRIOR_BONUS.get(str(prior.get("fit_experience", "")).lower(), 0.0)
        if bonus:
            for candidate in candidates:
                if candidate.size_label.upper() == str(prior["size_label"]).upper():
                    candidate.score = round(min(1.0, candidate.score + bonus), 4)
                    candidate.prior_note = (
                        f"You already wear size {candidate.size_label} at this brand "
                        f"and described it as {str(prior['fit_experience']).replace('_', ' ')}, "
                        f"which supports this recommendation."
                    )
            prior_note = prior.get("fit_experience")

    candidates.sort(key=_sort_key)
    best = candidates[0]

    if best.prior_note and not prior_note:
        prior_note = best.row.fit_type
    explanation_lines = _explain(
        best, body, preferred, unit, {"note": best.prior_note}, []
    )

    # The ladder follows the cut that actually won, so "the size either side"
    # is a real size step within one fit family rather than a jump to a
    # different cut that happens to sit next in the chest ordering.
    ladder = sorted(
        (c for c in candidates if c.fit_type == best.fit_type),
        key=lambda c: (
            c.row.size_order if c.row.size_order is not None else 999,
            c.row.chest_cm or 0.0,
            c.size_label,
        ),
    )

    best_index = next(i for i, c in enumerate(ladder) if c is best)
    alternatives: list[dict] = []

    def add_alternative(candidate: Candidate, direction: str) -> None:
        payload = _candidate_payload(candidate)
        payload["direction"] = direction
        payload["label"] = (
            "Tighter appearance" if direction == "tighter" else "Looser appearance"
        )
        alternatives.append(payload)

    if best_index > 0:
        add_alternative(ladder[best_index - 1], "tighter")
    if best_index < len(ladder) - 1:
        add_alternative(ladder[best_index + 1], "looser")

    # Second-best distinct size overall, even if it is not a neighbour.
    second_best = next(
        (c for c in candidates if c.size_label != best.size_label), None
    )

    # Regenerate the explanation now that alternatives are known.
    explanation_lines = _explain(
        best, body, preferred, unit, {"note": best.prior_note}, alternatives
    )

    components = []
    for key in ("chest", "shoulder", "waist", "length", "fit"):
        if key in best.components:
            component = dict(best.components[key])
            component["applied_weight"] = round(
                component["configured_weight"] / (best.applied_weight or 1.0), 4
            )
            components.append(component)

    confidence_note = (
        "Confidence reflects how complete and how trustworthy the measurements behind "
        "this recommendation are. It is not a probability that the garment will fit."
    )
    if best.row.data_quality == "illustrative_sample":
        confidence_note = (
            "Confidence is capped by the data: this size row is illustrative sample data, "
            "not an official brand measurement. " + confidence_note
        )

    missing_body = [
        label.replace("_cm", "")
        for label in body.missing()
        if label in {"chest_cm", "waist_cm", "shoulder_cm", "height_cm"}
    ]

    return {
        "data_available": True,
        "recommended_size": best.size_label,
        "recommended_fit": best.fit_type,
        "recommended_fit_label": fit_label(best.fit_type),
        "estimated_fit": best.estimated_fit,
        "estimated_fit_label": fit_label(best.estimated_fit),
        "compatibility_score": best.score,
        "score_percent": int(round(best.score * 100)),
        "confidence": best.confidence,
        "confidence_label": best.confidence_label,
        "confidence_note": confidence_note,
        "data_quality": best.row.data_quality,
        "source_url": best.row.source_url,
        "verified_at": str(best.row.verified_at) if best.row.verified_at else None,
        "chart_row_id": best.row.id,
        "measurements": best.measurements,
        "components": components,
        "explanation": " ".join(explanation_lines),
        "explanation_lines": explanation_lines,
        "alternatives": alternatives,
        "second_best": _candidate_payload(second_best) if second_best else None,
        "size_ladder": [
            {
                **_candidate_payload(candidate),
                "recommended": candidate.size_label == best.size_label,
                "chest_cm": candidate.row.chest_cm,
                "garment_length_cm": candidate.row.garment_length_cm,
            }
            for candidate in ladder
        ],
        "missing_measurements": missing_body,
        "weights": CATEGORY_WEIGHTS.get(category_slug, DEFAULT_WEIGHTS),
        "body": {
            "chest_cm": body.chest_cm,
            "shoulder_cm": body.shoulder_cm,
            "waist_cm": body.waist_cm,
            "height_cm": body.height_cm,
            "estimated": body.estimated,
        },
        "disclaimer": DISCLAIMER,
    }


# --------------------------------------------------------------------------- #
# Deriving a body profile from a size the user already wears
# --------------------------------------------------------------------------- #
def estimate_body_from_chart(
    row: ChartRow, category_slug: str, fit: str | None = None
) -> dict:
    """Invert a size chart row into estimated body measurements.

    Used only for the "Compare My Size" flow when a user knows their current
    size but has not entered measurements. The result is explicitly flagged as
    an estimate and lowers the confidence of anything computed from it.
    """
    fit_key = normalise_fit_key(fit or row.fit_type)
    offset = CATEGORY_EASE_OFFSET.get(category_slug, 0.0)

    chest = None
    if row.chest_cm:
        chest = round(row.chest_cm - (CHEST_EASE[fit_key].ideal + offset), 1)
    shoulder = None
    if row.shoulder_cm:
        shoulder = round(row.shoulder_cm - SHOULDER_EASE[fit_key].ideal, 1)
    waist = None
    if row.waist_cm:
        waist = round(row.waist_cm - (WAIST_EASE[fit_key].ideal + offset), 1)

    return {
        "chest_cm": chest,
        "shoulder_cm": shoulder,
        "waist_cm": waist,
        "height_cm": None,
        "hip_cm": None,
        "sleeve_cm": None,
        "estimated": True,
    }
