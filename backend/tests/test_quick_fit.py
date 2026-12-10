"""Tests for the signup-free quick fit check.

None of these requests carries an Authorization header: the whole point is that
a visitor gets an answer without an account.
"""

from __future__ import annotations

import pytest

QUICK_FIT = "/api/quick-fit"


def check(client, **payload):
    response = client.post(QUICK_FIT, json=payload)
    assert response.status_code == 200, response.text
    return response.json()


def test_quick_fit_needs_no_signup(client):
    body = check(client, brand_slug="hm", chest=40, waist=34, unit="in")
    assert body["signup_required"] is False
    assert body["matched"] is True
    assert body["best"]["size"]
    assert body["best"]["fit_label"]
    assert body["basis"]["chart_row_id"] is not None
    assert body["basis"]["data_quality"] in {"verified", "illustrative_sample"}


def test_quick_fit_headline_matches_the_asked_for_style(client):
    body = check(client, brand_slug="hm", chest=40, unit="in")
    assert body["headline"] == (
        f"H&M size {body['best']['size']} in {body['best']['fit_label']} suits a 40 inch chest."
    )
    assert "40 inch chest" in body["headline"]


def test_forty_inch_chest_lands_on_a_size_that_leaves_room(client):
    """H&M's stored charts carry regular and relaxed rows only (no slim).

    The regular cut is the one whose chosen size leaves the least room for a
    40 in chest, so it wins on measurements — not on the label.
    """
    body = check(client, brand_slug="hm", chest=40, unit="in")
    best = body["best"]
    assert best["fit"] == "regular"
    assert best["size"] == "L"
    assert best["within_band"] is True
    assert best["chest_cm"] > body["request"]["chest_cm"]


def test_a_brand_that_stocks_slim_rows_answers_with_slim(client):
    body = check(client, brand_slug="zara", chest=40, unit="in")
    assert body["best"]["fit"] == "slim"
    assert body["best"]["size"] == "L"


def test_every_other_fit_of_the_same_brand_is_listed(client):
    body = check(client, brand_slug="hm", chest=40, unit="in")
    fits = {entry["fit"] for entry in body["other_fits"]}
    assert fits == {"regular", "relaxed"}
    assert len(body["other_fits"]) >= 2
    recommended = [entry for entry in body["other_fits"] if entry["recommended"]]
    assert len(recommended) == 1
    for entry in body["other_fits"]:
        assert entry["fit_label"]
        assert entry["size"]
        assert entry["reason"]


def test_result_states_what_it_is_based_on(client):
    body = check(client, brand_slug="hm", chest=40, unit="in")
    assert body["basis"]["rows_compared"] > 0
    assert body["basis"]["fits_compared"] >= 2
    assert "chart_row_id" in body["basis"]
    assert body["reasons"]
    assert any("measures" in line for line in body["reasons"])


def test_disagreeing_chest_and_waist_produce_a_close_call(client):
    # A slim 39 with a 41 waist: the chest picks the size, and that size measures
    # narrower than the waist at the middle, which is the case to warn about.
    body = check(client, brand_slug="zara", chest=39, waist=41, unit="in")
    assert body["matched"] is True
    assert body["close_call"] is not None
    assert body["close_call"]["chest_size"] == body["best"]["size"]
    assert body["close_call"]["waist_size"] != body["close_call"]["chest_size"]
    assert "Close call" in body["inputs_note"]
    assert "narrower" in body["inputs_note"]


def test_inputs_note_is_always_present(client):
    for waist in (None, 34, 39):
        body = check(client, brand_slug="hm", chest=40, waist=waist, unit="in")
        assert body["inputs_note"]
        if waist is None:
            assert "waist" in body["inputs_note"]


def test_a_loose_waist_is_not_called_a_close_call(client):
    # A 34 in waist inside a roomy 40 in chest size is normal, not a warning.
    body = check(client, brand_slug="hm", chest=40, waist=34, unit="in")
    assert body["close_call"] is None
    assert "chest still decides" in body["inputs_note"].lower()


def test_waist_is_optional(client):
    body = check(client, brand_slug="hm", chest=40, unit="in")
    assert body["request"]["waist"] is None
    assert "waist" in body["inputs_note"]


def test_no_matching_row_is_reported_plainly(client):
    body = check(client, brand_slug="hm", chest=60, unit="in")
    assert body["matched"] is False
    assert body["headline"] is None
    assert "Nothing was guessed" in body["message"]
    assert body["nearest"]["chest_cm"] is not None
    assert body["other_fits"]


def test_very_small_chest_also_returns_no_match(client):
    body = check(client, brand_slug="zara", chest=24, unit="in")
    assert body["matched"] is False
    assert body["message"]


def test_centimetres_give_the_same_answer_as_inches(client):
    inches = check(client, brand_slug="hm", chest=40, waist=34, unit="in")
    centimetres = check(client, brand_slug="hm", chest=101.6, waist=86.36, unit="cm")
    assert centimetres["best"]["size"] == inches["best"]["size"]
    assert centimetres["best"]["fit"] == inches["best"]["fit"]
    assert "size L" in centimetres["headline"]
    assert "101.6 cm chest" in centimetres["headline"]
    assert "40 inch chest" in inches["headline"]


def test_decimals_are_accepted(client):
    body = check(client, brand_slug="hm", chest=39.5, unit="in")
    assert body["matched"] is True
    assert body["request"]["chest"] == pytest.approx(39.5)


def test_brand_defaults_to_a_stored_category(client):
    body = check(client, brand_slug="zara", chest=40)
    assert body["category"]["slug"] == "t-shirts"
    assert body["brand"]["slug"] == "zara"


def test_unknown_brand_is_a_404(client):
    response = client.post(QUICK_FIT, json={"brand_slug": "does-not-exist", "chest": 40})
    assert response.status_code == 404


def test_implausible_inputs_are_rejected_with_a_readable_message(client):
    response = client.post(QUICK_FIT, json={"brand_slug": "hm", "chest": 5})
    assert response.status_code == 422
    assert "Chest" in response.json()["detail"]

    missing_brand = client.post(QUICK_FIT, json={"chest": 40})
    assert missing_brand.status_code == 422
    assert "brand" in missing_brand.json()["detail"].lower()


def test_womens_check_is_refused_instead_of_substituted(client):
    response = client.post(
        QUICK_FIT, json={"brand_slug": "hm", "chest": 40, "gender": "women"}
    )
    assert response.status_code == 400
    assert "women" in response.json()["detail"].lower()
