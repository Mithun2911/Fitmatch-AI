"""End-to-end API tests against a seeded, isolated database."""

from __future__ import annotations

import uuid

import pytest


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_catalog_is_seeded(client, brands):
    assert len(brands) >= 8
    slugs = {brand["slug"] for brand in brands}
    assert {"hm", "zara", "uniqlo", "levis", "pepe-jeans", "nike", "adidas", "roadster"} <= slugs
    assert all(brand["sizes_covered"] > 0 for brand in brands)


def test_fit_guide_covers_every_fit(client):
    response = client.get("/api/fit-guide")
    assert response.status_code == 200
    keys = {entry["key"] for entry in response.json()["fits"]}
    assert {"slim", "regular", "relaxed", "oversized", "boxy", "athletic", "skinny", "straight"} <= keys


def test_size_charts_are_grouped_by_fit(client, hm_id):
    response = client.get(f"/api/brands/{hm_id}/size-charts", params={"category_slug": "t-shirts"})
    assert response.status_code == 200
    body = response.json()
    assert body["data_available"] is True
    assert body["groups"]
    row = body["groups"][0]["rows"][0]
    assert row["data_quality"] in {"verified", "illustrative_sample"}
    assert row["measurement_type"] == "finished"


def test_register_login_and_me(client):
    email = f"alex-{uuid.uuid4().hex[:8]}@example.com"
    created = client.post(
        "/api/auth/register",
        json={"name": "Alex Doe", "email": email, "password": "Secret123", "preferred_unit": "in"},
    )
    assert created.status_code == 201, created.text
    token = created.json()["access_token"]

    assert client.get("/api/auth/me").status_code == 401
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == email

    login = client.post("/api/auth/login", json={"email": email, "password": "Secret123"})
    assert login.status_code == 200
    assert login.json()["user"]["email"] == email

    bad = client.post("/api/auth/login", json={"email": email, "password": "wrong-password"})
    assert bad.status_code == 401


def test_registration_validation(client):
    duplicate = client.post(
        "/api/auth/register",
        json={"name": "Dup User", "email": "dupe@example.com", "password": "Secret123"},
    )
    assert duplicate.status_code == 201
    again = client.post(
        "/api/auth/register",
        json={"name": "Dup User", "email": "dupe@example.com", "password": "Secret123"},
    )
    assert again.status_code == 409

    weak = client.post(
        "/api/auth/register",
        json={"name": "Weak Pass", "email": "weak@example.com", "password": "abcdefgh"},
    )
    assert weak.status_code == 422
    assert "number" in weak.json()["detail"].lower()

    bad_email = client.post(
        "/api/auth/register",
        json={"name": "Bad Email", "email": "not-an-email", "password": "Secret123"},
    )
    assert bad_email.status_code == 422


def test_measurements_convert_inches_to_centimetres(client, user):
    headers, _ = user
    response = client.put(
        "/api/measurements",
        headers=headers,
        json={"unit": "in", "chest": 38, "shoulder": 17, "waist": 32, "height": 70},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["values_cm"]["chest_cm"] == pytest.approx(96.5, abs=0.05)
    assert body["values"]["chest_cm"] == pytest.approx(38.0, abs=0.01)
    assert body["completeness"] == 1.0
    assert body["missing"] == []

    switched = client.put("/api/measurements", headers=headers, json={"unit": "cm"})
    assert switched.status_code == 200
    assert switched.json()["unit"] == "cm"
    assert switched.json()["values"]["chest_cm"] == pytest.approx(96.5, abs=0.05)


def test_measurement_validation_rejects_impossible_values(client, user):
    headers, _ = user
    response = client.put("/api/measurements", headers=headers, json={"unit": "cm", "chest": 38})
    assert response.status_code == 422
    assert "out of range" in response.json()["detail"].lower()


def test_measurement_history_records_changes(client, user):
    headers, _ = user
    client.put("/api/measurements", headers=headers, json={"unit": "in", "chest": 38})
    client.put("/api/measurements", headers=headers, json={"unit": "in", "waist": 32})
    history = client.get("/api/measurements/history", headers=headers)
    assert history.status_code == 200
    assert len(history.json()) == 2


def test_recommendation_requires_measurements(client, user, hm_id):
    headers, _ = user
    response = client.post(
        "/api/recommendations", headers=headers, json={"brand_id": hm_id, "category_slug": "t-shirts"}
    )
    assert response.status_code == 400
    assert "measurement" in response.json()["detail"].lower()


def test_recommendation_end_to_end(client, user, hm_id):
    headers, _ = user
    client.put(
        "/api/measurements",
        headers=headers,
        json={"unit": "in", "chest": 38, "shoulder": 17, "waist": 32, "height": 70},
    )
    client.put("/api/users/me/fit-preference", headers=headers, json={"preferred_fit": "regular"})

    response = client.post(
        "/api/recommendations", headers=headers, json={"brand_id": hm_id, "category_slug": "t-shirts"}
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    result = payload["result"]

    assert result["data_available"] is True
    assert result["recommended_size"] in {"S", "M", "L", "XL", "XXL"}
    assert 0 < result["compatibility_score"] <= 1
    assert result["confidence"] <= 99
    assert result["explanation"]
    assert result["components"]
    assert result["alternatives"]
    assert payload["recommendation_id"] is not None

    detail = client.get(f"/api/recommendations/{payload['recommendation_id']}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["recommended_size"] == result["recommended_size"]

    listing = client.get("/api/recommendations", headers=headers)
    assert listing.status_code == 200
    assert len(listing.json()) == 1


def test_recommendation_is_deterministic_and_measurement_driven(client):
    def run(chest: float) -> str:
        email = f"det-{uuid.uuid4().hex[:8]}@example.com"
        token = client.post(
            "/api/auth/register",
            json={"name": "Det User", "email": email, "password": "Secret123"},
        ).json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        client.put(
            "/api/measurements",
            headers=headers,
            json={"unit": "cm", "chest": chest, "shoulder": 44, "waist": 84, "height": 178},
        )
        brand_id = next(b["id"] for b in client.get("/api/brands").json() if b["slug"] == "hm")
        response = client.post(
            "/api/recommendations",
            headers=headers,
            json={"brand_id": brand_id, "category_slug": "t-shirts"},
        )
        return response.json()["result"]["recommended_size"]

    small = run(96.5)
    large = run(112.5)
    order = ["XS", "S", "M", "L", "XL", "XXL"]
    assert order.index(large) >= order.index(small)
    assert run(96.5) == small


def test_recommendation_reports_missing_brand_data(client, user, brand_ids_by_slug):
    headers, _ = user
    client.put("/api/measurements", headers=headers, json={"unit": "in", "chest": 38})
    response = client.post(
        "/api/recommendations",
        headers=headers,
        json={"brand_slug": "levis", "category_slug": "t-shirts", "fit_type": "skinny"},
    )
    assert response.status_code == 200
    result = response.json()["result"]
    assert result["data_available"] is False
    assert result["message"]


def test_compare_across_brands(client, user, brand_ids_by_slug):
    headers, _ = user
    client.put(
        "/api/measurements",
        headers=headers,
        json={"unit": "in", "chest": 38, "shoulder": 17, "waist": 32, "height": 70},
    )
    chosen = ["hm", "zara", "pepe-jeans", "levis"]
    response = client.post(
        "/api/compare",
        headers=headers,
        json={
            "brand_ids": [brand_ids_by_slug[slug] for slug in chosen],
            "category_slug": "t-shirts",
            "preferred_fit": "regular",
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert len(body["results"]) == 4
    assert all(item["data_available"] for item in body["results"])
    assert body["best_match_brand_id"] in [brand_ids_by_slug[slug] for slug in chosen]
    assert body["measurements_estimated"] is False


def test_compare_can_estimate_from_a_current_size(client, user, brand_ids_by_slug):
    headers, _ = user
    response = client.post(
        "/api/compare",
        headers=headers,
        json={
            "brand_ids": [brand_ids_by_slug["hm"], brand_ids_by_slug["zara"]],
            "category_slug": "t-shirts",
            "current_brand_id": brand_ids_by_slug["hm"],
            "current_size": "M",
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["body_source"] == "current_size"
    assert body["measurements_estimated"] is True
    assert body["body"]["chest_cm"] is not None


def test_compare_requires_measurements_without_a_reference_size(client, user, brand_ids_by_slug):
    headers, _ = user
    response = client.post(
        "/api/compare",
        headers=headers,
        json={"brand_ids": [brand_ids_by_slug["hm"]], "category_slug": "t-shirts"},
    )
    assert response.status_code == 400


def test_feedback_and_save_toggle(client, user, hm_id):
    headers, _ = user
    client.put(
        "/api/measurements", headers=headers, json={"unit": "in", "chest": 38, "height": 70}
    )
    rec_id = client.post(
        "/api/recommendations", headers=headers, json={"brand_id": hm_id, "category_slug": "t-shirts"}
    ).json()["recommendation_id"]

    feedback = client.post(
        f"/api/recommendations/{rec_id}/feedback", headers=headers, json={"verdict": "perfect"}
    )
    assert feedback.status_code == 200
    assert feedback.json()["verdict"] == "perfect"

    saved = client.post(f"/api/recommendations/{rec_id}/save", headers=headers)
    assert saved.json()["saved"] is True
    unsaved = client.post(f"/api/recommendations/{rec_id}/save", headers=headers)
    assert unsaved.json()["saved"] is False


def test_users_cannot_read_another_users_recommendation(client, user, hm_id):
    first_headers, _ = user
    client.put("/api/measurements", headers=first_headers, json={"unit": "in", "chest": 38})
    rec_id = client.post(
        "/api/recommendations",
        headers=first_headers,
        json={"brand_id": hm_id, "category_slug": "t-shirts"},
    ).json()["recommendation_id"]

    # A second, unrelated account must not be able to read the first one's data.
    token = client.post(
        "/api/auth/register",
        json={
            "name": "Other Wearer",
            "email": f"other-{uuid.uuid4().hex[:8]}@example.com",
            "password": "Secret123",
        },
    ).json()["access_token"]
    response = client.get(
        f"/api/recommendations/{rec_id}", headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 404


def test_saved_brands_and_dashboard(client, user, hm_id, tshirt_category):
    headers, _ = user
    saved = client.post(
        "/api/users/me/saved-brands",
        headers=headers,
        json={
            "brand_id": hm_id,
            "category_id": tshirt_category["id"],
            "current_size": "M",
            "fit_experience": "comfortable",
        },
    )
    assert saved.status_code == 201, saved.text
    assert saved.json()["brand_name"] == "H&M"

    dashboard = client.get("/api/users/me/dashboard", headers=headers)
    assert dashboard.status_code == 200
    body = dashboard.json()
    assert body["stats"]["saved_brands"] == 1
    assert body["profile_completion"]["percent"] > 0
    assert any(step["key"] == "saved_brand" and step["done"] for step in body["profile_completion"]["steps"])


def test_admin_endpoints_are_protected(client, user):
    headers, _ = user
    assert client.get("/api/admin/summary", headers=headers).status_code == 403
    assert client.get("/api/admin/summary").status_code == 401


def test_admin_can_manage_size_charts(client, admin_headers, hm_id, tshirt_category):
    summary = client.get("/api/admin/summary", headers=admin_headers)
    assert summary.status_code == 200
    assert summary.json()["chart_rows"] > 0

    created = client.post(
        "/api/admin/size-charts",
        headers=admin_headers,
        json={
            "brand_id": hm_id,
            "category_id": tshirt_category["id"],
            "size_label": "XXXL",
            "fit_type": "regular",
            "size_order": 9,
            "chest_cm": 130,
            "waist_cm": 126,
            "shoulder_cm": 53,
            "garment_length_cm": 79,
            "data_quality": "verified",
            "source_url": "https://example.com/verified-chart",
            "verified_at": "2026-01-15",
        },
    )
    assert created.status_code == 201, created.text
    chart_id = created.json()["id"]

    duplicate = client.post(
        "/api/admin/size-charts",
        headers=admin_headers,
        json={
            "brand_id": hm_id,
            "category_id": tshirt_category["id"],
            "size_label": "XXXL",
            "fit_type": "regular",
        },
    )
    assert duplicate.status_code == 409

    updated = client.put(
        f"/api/admin/size-charts/{chart_id}",
        headers=admin_headers,
        json={"chest_cm": 131.5},
    )
    assert updated.status_code == 200
    assert updated.json()["chest_cm"] == pytest.approx(131.5)

    deleted = client.delete(f"/api/admin/size-charts/{chart_id}", headers=admin_headers)
    assert deleted.status_code == 204


def test_admin_brand_crud(client, admin_headers):
    created = client.post(
        "/api/admin/brands",
        headers=admin_headers,
        json={"name": "Test Atelier", "country": "France", "website": "https://example.com"},
    )
    assert created.status_code == 201
    brand_id = created.json()["id"]

    listed = client.get("/api/brands").json()
    assert any(brand["id"] == brand_id for brand in listed)

    deleted = client.delete(f"/api/admin/brands/{brand_id}", headers=admin_headers)
    assert deleted.status_code == 204


def test_data_quality_report(client, admin_headers):
    response = client.get("/api/admin/quality", headers=admin_headers)
    assert response.status_code == 200
    assert response.json()["brands"]
    assert "illustrative_sample" in response.json()["note"]
