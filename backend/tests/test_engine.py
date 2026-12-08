"""Unit tests for the pure recommendation engine."""

from __future__ import annotations

import pytest

from app.services.engine import (
    BodySnapshot,
    ChartRow,
    band_score,
    classify_fit_from_ease,
    estimate_body_from_chart,
    expected_garment_length,
    recommend,
)
from app.services.fit_reference import FitBand, fit_affinity, fit_distance


def _row(size: str, chest: float, shoulder: float, waist: float, length: float,
         fit: str = "regular", quality: str = "verified") -> ChartRow:
    return ChartRow(
        id=hash(size) % 1000,
        size_label=size,
        fit_type=fit,
        chest_cm=chest,
        shoulder_cm=shoulder,
        waist_cm=waist,
        garment_length_cm=length,
        data_quality=quality,
    )


REGULAR_ROWS = [
    _row("S", 100, 43, 96, 68),
    _row("M", 106, 45, 102, 71),
    _row("L", 112, 47, 108, 73),
    _row("XL", 118, 49, 114, 75),
]

BODY = BodySnapshot(
    chest_cm=96.5, shoulder_cm=43.2, waist_cm=81.3, height_cm=177.8, preferred_fit="regular"
)


def test_band_score_is_maximal_inside_the_band():
    band = FitBand(9, 13, 18)
    assert band_score(13, band) == pytest.approx(1.0)
    assert band_score(18, band) >= 0.85
    assert band_score(9, band) >= 0.85
    assert band_score(40, band) < 0.1


def test_band_score_decays_smoothly_outside_the_band():
    band = FitBand(9, 13, 18)
    just_outside = band_score(20, band)
    far_outside = band_score(30, band)
    assert 0 < far_outside < just_outside < 0.88


def test_expected_length_scales_with_height():
    short = expected_garment_length(BodySnapshot(height_cm=165), "t-shirts", "regular")
    tall = expected_garment_length(BodySnapshot(height_cm=190), "t-shirts", "regular")
    assert short < tall
    assert expected_garment_length(BodySnapshot(height_cm=None), "t-shirts", "regular") is None


def test_fit_distance_and_affinity():
    assert fit_distance("regular", "regular") == 0
    assert fit_distance("regular", "relaxed") == 1
    assert fit_distance("slim", "regular") == 2
    assert fit_affinity("relaxed", "relaxed") == 1.0
    assert fit_affinity("oversized", "regular") < fit_affinity("relaxed", "regular")


def test_classify_fit_from_ease():
    assert classify_fit_from_ease(13) == "regular"
    assert classify_fit_from_ease(4) in {"skinny", "slim"}
    assert classify_fit_from_ease(30) in {"boxy", "oversized"}
    assert classify_fit_from_ease(None) is None


def test_recommends_the_size_whose_ease_matches_the_preference():
    result = recommend(REGULAR_ROWS, BODY, "t-shirts", "T-Shirts", "regular", unit="in")
    assert result["data_available"] is True
    assert result["recommended_size"] == "M"
    assert result["compatibility_score"] > 0.8
    assert result["confidence"] >= 80
    assert "chest" in result["measurements"]
    assert result["explanation"]
    assert len(result["alternatives"]) == 2
    directions = {item["direction"] for item in result["alternatives"]}
    assert directions == {"tighter", "looser"}


def test_preferring_a_bigger_fit_shifts_the_recommendation_up():
    regular = recommend(REGULAR_ROWS, BODY, "t-shirts", "T-Shirts", "regular", unit="in")
    oversized = recommend(REGULAR_ROWS, BODY, "t-shirts", "T-Shirts", "oversized", unit="in")
    order = {row.size_label: index for index, row in enumerate(REGULAR_ROWS)}
    assert order[oversized["recommended_size"]] >= order[regular["recommended_size"]]


def test_a_larger_body_gets_a_larger_size():
    bigger = BodySnapshot(
        chest_cm=112.5, shoulder_cm=47.5, waist_cm=97.3, height_cm=182.9, preferred_fit="regular"
    )
    small = recommend(REGULAR_ROWS, BODY, "t-shirts", "T-Shirts", "regular", unit="in")
    large = recommend(REGULAR_ROWS, bigger, "t-shirts", "T-Shirts", "regular", unit="in")
    labels = [row.size_label for row in REGULAR_ROWS]
    assert labels.index(large["recommended_size"]) > labels.index(small["recommended_size"])


def test_sample_data_quality_lowers_confidence():
    verified = recommend(REGULAR_ROWS, BODY, "t-shirts", "T-Shirts", "regular", unit="in")
    sample_rows = [
        _row(row.size_label, row.chest_cm, row.shoulder_cm, row.waist_cm,
             row.garment_length_cm, quality="illustrative_sample")
        for row in REGULAR_ROWS
    ]
    sample = recommend(sample_rows, BODY, "t-shirts", "T-Shirts", "regular", unit="in")
    assert sample["confidence"] < verified["confidence"]
    assert "illustrative" in sample["explanation"].lower()


def test_missing_measurements_are_reported_and_reduce_confidence():
    sparse = BodySnapshot(chest_cm=96.5, preferred_fit="regular")
    result = recommend(REGULAR_ROWS, sparse, "t-shirts", "T-Shirts", "regular", unit="in")
    complete = recommend(REGULAR_ROWS, BODY, "t-shirts", "T-Shirts", "regular", unit="in")

    assert result["data_available"] is True
    assert "shoulder" in result["missing_measurements"]
    assert "waist" in result["missing_measurements"]
    assert result["confidence"] < complete["confidence"]
    assert result["confidence"] < 80
    assert all(component["key"] != "waist" for component in result["components"])


def test_empty_chart_reports_unavailable_data():
    result = recommend([], BODY, "t-shirts", "T-Shirts", "regular", unit="in")
    assert result["data_available"] is False
    assert "No garment measurements" in result["message"]


def test_estimate_body_from_chart_inverts_the_ease_model():
    row = _row("M", 106, 45, 102, 71)
    estimate = estimate_body_from_chart(row, "t-shirts", "regular")
    assert estimate["estimated"] is True
    assert estimate["chest_cm"] == pytest.approx(106 - 13)
    assert estimate["shoulder_cm"] == pytest.approx(45 - 2.5)


def test_scores_are_deterministic():
    first = recommend(REGULAR_ROWS, BODY, "t-shirts", "T-Shirts", "regular", unit="in")
    second = recommend(REGULAR_ROWS, BODY, "t-shirts", "T-Shirts", "regular", unit="in")
    assert first["compatibility_score"] == second["compatibility_score"]
    assert first["confidence"] == second["confidence"]
