"""The signup-free quick fit check.

One narrow question: given a chest (and optionally a waist) and one brand, which
size and which fit on that brand's *stored* chart would sit correctly?

It reuses the same ease model as the full engine (``fit_reference.py``) and the
same per-row scoring (``engine.evaluate_candidate``), so the numbers here cannot
drift from the numbers in the detailed flow.

How the size is chosen
----------------------
Within one cut, the answer is **the smallest size whose chest ease clears the
minimum room that cut is designed to leave**. A size further up the ladder always
adds room, so it is never the better answer for a given chest — this is the same
reason a shop assistant hands you the next size down in a relaxed cut.

Across cuts, the answer is the cut whose chosen size leaves the least room, i.e.
the closest measurement match on that brand's chart. Every other cut the brand
stocks is returned too, with its own size, so the shopper can compare.

Two rules keep it honest:

* Every answer names the chart row it came from — id, measurements and data
  quality travel with the result.
* If no stored row sits close to the chest, the result says so and reports how
  far the nearest row is. It never invents a size.

No database writes, no user, no profile: this is pure maths over chart rows.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from app.services.engine import DISCLAIMER, BodySnapshot, ChartRow, evaluate_candidate
from app.services.fit_reference import (
    CATEGORY_EASE_OFFSET,
    CHEST_EASE,
    WAIST_EASE,
    FitBand,
    fit_label,
    normalise_fit_key,
)
from app.services.units import from_cm, normalise_unit

#: How far outside a cut's chest band a row may sit and still count as a match.
#: 3 cm (about 1.2 in) is roughly one grading step between adjacent sizes.
CHEST_MARGIN_CM = 3.0

#: Plain-language descriptions of how each cut behaves, independent of numbers.
FIT_REASON: dict[str, str] = {
    "skinny": "Skinny Fit is the closest cut on the chart.",
    "slim": "Slim Fit runs close to the body, so it needs a size with only a little room at the chest.",
    "athletic": "Athletic Fit leaves room across the chest and tapers at the waist.",
    "regular": "Regular Fit is the balanced cut, so it takes the size whose chest sits a little above yours.",
    "straight": "Straight Fit keeps the same width from chest to hem.",
    "relaxed": "Relaxed Fit is cut roomy, so it hangs away from the body by design.",
    "boxy": "Boxy Fit is wide and short, so it needs width at the chest and a shorter body.",
    "oversized": "Oversized Fit is meant to look big, so it leaves the most room of any cut.",
}


# --------------------------------------------------------------------------- #
# Geometry helpers
# --------------------------------------------------------------------------- #
def _shifted(table: dict[str, FitBand], fit: str, offset: float) -> FitBand:
    band = table.get(fit, table["regular"])
    return FitBand(band.lo + offset, band.ideal + offset, band.hi + offset)


def _outside(band: FitBand, value: float) -> float:
    """Distance from a value to a band, in cm. Zero when inside."""
    if band.lo <= value <= band.hi:
        return 0.0
    return round(band.lo - value if value < band.lo else value - band.hi, 2)


def _measure(value_cm: float | None, unit: str) -> str:
    if value_cm is None:
        return "—"
    if normalise_unit(unit) == "in":
        return f"{round(from_cm(value_cm, 'in'), 1):g} in"
    return f"{round(value_cm, 1):g} cm"


def _body(value_cm: float, unit: str) -> str:
    if normalise_unit(unit) == "in":
        return f"{round(from_cm(value_cm, 'in'), 1):g} inch"
    return f"{round(value_cm, 1):g} cm"


# --------------------------------------------------------------------------- #
# Row evaluation
# --------------------------------------------------------------------------- #
@dataclass
class RowScore:
    row: ChartRow
    fit: str
    score: float
    confidence: int
    confidence_label: str
    chest_ease: float | None
    waist_ease: float | None
    chest_band: FitBand
    waist_band: FitBand
    chest_margin: float
    waist_margin: float

    @property
    def size(self) -> str:
        return self.row.size_label

    @property
    def accepted(self) -> bool:
        return self.chest_ease is not None and self.chest_margin <= CHEST_MARGIN_CM

    @property
    def order(self) -> int:
        return self.row.size_order if self.row.size_order is not None else 0


def _score_row(row: ChartRow, body: BodySnapshot, category_slug: str) -> RowScore:
    offset = CATEGORY_EASE_OFFSET.get(category_slug, 0.0)
    fit = normalise_fit_key(row.fit_type)
    chest_band = _shifted(CHEST_EASE, fit, offset)
    waist_band = _shifted(WAIST_EASE, fit, offset)

    chest_ease = (
        round(row.chest_cm - body.chest_cm, 2) if row.chest_cm and body.chest_cm else None
    )
    waist_ease = (
        round(row.waist_cm - body.waist_cm, 2) if row.waist_cm and body.waist_cm else None
    )

    # The garment is judged against the cut it is actually sold as, so a slim row
    # is compared with the slim band rather than with a shopper preference.
    candidate = evaluate_candidate(row, body, category_slug, preferred_fit=fit)

    return RowScore(
        row=row,
        fit=fit,
        score=candidate.score,
        confidence=candidate.confidence,
        confidence_label=candidate.confidence_label,
        chest_ease=chest_ease,
        waist_ease=waist_ease,
        chest_band=chest_band,
        waist_band=waist_band,
        chest_margin=_outside(chest_band, chest_ease) if chest_ease is not None else 999.0,
        waist_margin=_outside(waist_band, waist_ease) if waist_ease is not None else 999.0,
    )


def _pick(items: Sequence[RowScore]) -> RowScore | None:
    """Smallest size that clears the cut's minimum room, else the closest row."""
    usable = [item for item in items if item.chest_ease is not None]
    if not usable:
        return None
    inside = sorted(
        (item for item in usable if item.chest_margin == 0.0),
        key=lambda item: (item.order, -item.score),
    )
    if inside:
        return inside[0]
    return min(usable, key=lambda item: (item.chest_margin, item.order))


def _payload(item: RowScore, unit: str, recommended: bool = False) -> dict:
    return {
        "fit": item.fit,
        "fit_label": fit_label(item.fit),
        "size": item.size,
        "recommended": recommended,
        "matched": item.accepted,
        "score_percent": int(round(item.score * 100)),
        "confidence": item.confidence,
        "confidence_label": item.confidence_label,
        "chest_cm": round(item.row.chest_cm, 1) if item.row.chest_cm else None,
        "waist_cm": round(item.row.waist_cm, 1) if item.row.waist_cm else None,
        "garment_chest": _measure(item.row.chest_cm, unit),
        "chest_ease_cm": item.chest_ease,
        "room": _measure(item.chest_ease, unit) if item.chest_ease is not None else None,
        "waist_ease_cm": item.waist_ease,
        "within_band": item.chest_margin == 0.0,
        "chest_band_cm": item.chest_band.as_dict(),
        "minimum_room": _measure(item.chest_band.lo, unit),
        "size_order": item.order,
        "chart_row_id": item.row.id,
        "data_quality": item.row.data_quality,
        "source_url": item.row.source_url,
        "reason": FIT_REASON.get(item.fit, "This is how the cut is described on file."),
    }


# --------------------------------------------------------------------------- #
# Answer assembly
# --------------------------------------------------------------------------- #
def quick_fit_answer(
    *,
    brand: dict,
    category: dict,
    rows: Sequence[ChartRow],
    body: BodySnapshot,
    unit: str = "in",
) -> dict:
    """Compare every stored row for one brand and return the check's answer."""
    base = {
        "brand": brand,
        "category": category,
        "signup_required": False,
        "request": {
            "chest": round(from_cm(body.chest_cm, unit), 2) if body.chest_cm else None,
            "waist": round(from_cm(body.waist_cm, unit), 2) if body.waist_cm else None,
            "unit": "cm" if normalise_unit(unit) == "cm" else "in",
            "chest_cm": body.chest_cm,
            "waist_cm": body.waist_cm,
        },
        "disclaimer": DISCLAIMER,
    }

    if not rows or not body.chest_cm:
        return {
            **base,
            "matched": False,
            "headline": None,
            "message": (
                f"{brand['name']} has no stored {category['name'].lower()} measurements to "
                "compare yet. Nothing was guessed — try another brand or category."
            ),
            "other_fits": [],
            "basis": {"rows_compared": 0, "fits_compared": 0, "data_quality": "unavailable"},
        }

    scored = [_score_row(row, body, category["slug"]) for row in rows]

    families: dict[str, list[RowScore]] = {}
    for item in scored:
        families.setdefault(item.fit, []).append(item)

    picks = {fit: _pick(items) for fit, items in families.items()}
    accepted = sorted(
        (item for item in picks.values() if item is not None and item.accepted),
        key=lambda item: (item.chest_ease or 0.0, item.chest_margin, -item.score),
    )
    best = accepted[0] if accepted else None
    chest_label = _body(body.chest_cm, unit)

    if best is None:
        nearest = min(scored, key=lambda item: (item.chest_margin, -item.score))
        gap = _measure(nearest.chest_margin, unit)
        direction = "small" if (nearest.chest_ease or 0.0) < 0 else "large"
        span = [row.chest_cm for row in rows if row.chest_cm]
        span_text = (
            f"its {len(families)} cuts run from {_measure(min(span), unit)} to "
            f"{_measure(max(span), unit)} at the chest"
            if span
            else "its chest measurements are incomplete"
        )
        return {
            **base,
            "matched": False,
            "headline": None,
            "message": (
                f"No stored {brand['name']} {category['name'].lower()} size sits close to a "
                f"{chest_label} chest: {span_text}. The nearest is {fit_label(nearest.fit)} "
                f"size {nearest.size} at {_measure(nearest.row.chest_cm, unit)}, about {gap} "
                f"too {direction}. Nothing was guessed — from the data on file, this brand "
                "is not where that chest should buy."
            ),
            "nearest": _payload(nearest, unit),
            "other_fits": [
                {
                    **_payload(item, unit),
                    "note": (
                        "No size on file for this cut sits close to your chest."
                        if not item.accepted
                        else ""
                    ),
                }
                for item in picks.values()
                if item is not None
            ],
            "basis": {
                "rows_compared": len(scored),
                "fits_compared": len(families),
                "nearest_chart_row_id": nearest.row.id,
                "data_quality": nearest.row.data_quality,
                "source_url": nearest.row.source_url,
                "note": (
                    "Every size row stored for this brand and category was compared with your "
                    "chest using the ease band of the cut it is sold as."
                ),
            },
        }

    payload = _payload(best, unit, recommended=True)
    headline = (
        f"{brand['name']} size {best.size} in {fit_label(best.fit)} suits a "
        f"{chest_label} chest."
    )

    reasons = [FIT_REASON.get(best.fit, "This is how the cut is described on file.")]
    reasons.append(
        f"Size {best.size} measures {_measure(best.row.chest_cm, unit)} around the chest. "
        f"Your chest is {_measure(body.chest_cm, unit)}, so that leaves "
        f"{_measure(best.chest_ease or 0.0, unit)} of room."
    )
    if best.chest_margin == 0.0:
        reasons.append(
            f"{fit_label(best.fit)} is designed to leave at least "
            f"{_measure(best.chest_band.lo, unit)} of room at the chest, and size "
            f"{best.size} is the smallest size on file that clears it."
        )
    else:
        reasons.append(
            f"{fit_label(best.fit)} is designed to leave at least "
            f"{_measure(best.chest_band.lo, unit)} of room at the chest. No size on file "
            f"reaches that for you; size {best.size} comes within "
            f"{_measure(best.chest_margin, unit)} of it, so this is a close call."
        )
    if best.waist_ease is not None:
        if best.waist_ease >= 0:
            reasons.append(f"At the waist it leaves {_measure(best.waist_ease, unit)}.")
        else:
            reasons.append(
                f"The waist is {_measure(abs(best.waist_ease), unit)} narrower than yours, "
                "so it relies on the fabric's stretch."
            )

    # The waist is a cross-check, not a second vote: a size is flagged only when
    # it would genuinely be narrow at the middle for the measurement given.
    family = sorted(families[best.fit], key=lambda item: item.order)
    close_call = None
    inputs_note = "Add a waist measurement to double-check the size at the middle."
    if body.waist_cm and best.waist_ease is not None:
        larger = next((item for item in family if item.order > best.order), None)
        if best.waist_ease < best.waist_band.lo:
            close_call = {
                "chest_size": best.size,
                "waist_size": larger.size if larger else best.size,
                "note": (
                    f"Close call: the chest points to {best.size}, but at the waist this "
                    f"{fit_label(best.fit)} measures "
                    f"{_measure(abs(best.waist_ease), unit)} narrower than your "
                    f"{_measure(body.waist_cm, unit)} measurement."
                    + (
                        f" Take {larger.size} if your waist is the priority; it adds "
                        f"room at the chest as well."
                        if larger
                        else " There is no larger size on this chart to move up to."
                    )
                ),
            }
            inputs_note = close_call["note"]
        elif best.waist_ease > best.waist_band.hi:
            inputs_note = (
                f"Your waist leaves {_measure(best.waist_ease, unit)} of room — more than "
                f"this cut usually leaves ({_measure(best.waist_band.hi, unit)}), which is "
                f"normal for {fit_label(best.fit)}. The chest still decides the size."
            )
        else:
            inputs_note = "Your chest and waist both sit inside this size's ranges."

    other_fits = []
    for fit, item in picks.items():
        if item is None:
            continue
        entry = _payload(item, unit, recommended=item is best)
        if not item.accepted:
            entry["note"] = (
                "No size on file for this cut sits within "
                f"{_measure(CHEST_MARGIN_CM, unit)} of your chest."
            )
        other_fits.append(entry)
    other_fits.sort(key=lambda entry: (not entry["recommended"], not entry["matched"]))

    return {
        **base,
        "matched": True,
        "headline": headline,
        "message": None,
        "best": payload,
        "reason": " ".join(reasons),
        "reasons": reasons,
        "close_call": close_call,
        "inputs_note": inputs_note,
        "other_fits": other_fits,
        "basis": {
            "rows_compared": len(scored),
            "fits_compared": len(families),
            "chart_row_id": best.row.id,
            "chart_row_size": best.size,
            "chart_row_fit": best.fit,
            "garment_chest_cm": payload["chest_cm"],
            "garment_waist_cm": payload["waist_cm"],
            "data_quality": best.row.data_quality,
            "source_url": best.row.source_url,
            "note": (
                "Based on the stored size-chart row for this brand, category, size and cut. "
                "Your chest decides the size; the waist is used as a cross-check."
            ),
        },
    }
