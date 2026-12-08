"""Shared pytest fixtures: an isolated SQLite database plus a seeded test client."""

from __future__ import annotations

import os
import tempfile
import uuid
from pathlib import Path

TEST_DB = Path(tempfile.gettempdir()) / "fitmatch_test.db"
if TEST_DB.exists():
    try:
        TEST_DB.unlink()
    except OSError:  # pragma: no cover - Windows file lock from a previous run
        pass

# Environment must be set before the application package is imported.
os.environ["FITMATCH_DATABASE_URL"] = "sqlite:///" + TEST_DB.as_posix()
os.environ["FITMATCH_JWT_SECRET"] = "test-secret-not-for-production"
os.environ["FITMATCH_SEED_ON_START"] = "true"
os.environ["FITMATCH_ADMIN_EMAIL"] = "admin@fitmatch.test"
os.environ["FITMATCH_ADMIN_PASSWORD"] = "AdminTest123"

import pytest  # noqa: E402


@pytest.fixture(scope="session")
def client():
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def user(client):
    """A freshly registered user; returns (headers, payload)."""
    email = f"user-{uuid.uuid4().hex[:10]}@example.com"
    response = client.post(
        "/api/auth/register",
        json={
            "name": "Test Wearer",
            "email": email,
            "password": "Testing123",
            "country": "India",
            "preferred_unit": "in",
            "gender": "men",
        },
    )
    assert response.status_code == 201, response.text
    payload = response.json()
    return {"Authorization": f"Bearer {payload['access_token']}"}, payload["user"]


@pytest.fixture()
def admin_headers(client):
    response = client.post(
        "/api/auth/login",
        json={"email": "admin@fitmatch.test", "password": "AdminTest123"},
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture()
def brands(client):
    response = client.get("/api/brands")
    assert response.status_code == 200
    return response.json()


def _brand_id(brands: list[dict], slug: str) -> int:
    return next(brand["id"] for brand in brands if brand["slug"] == slug)


@pytest.fixture()
def hm_id(brands):
    return _brand_id(brands, "hm")


@pytest.fixture()
def brand_ids_by_slug(brands):
    return {brand["slug"]: brand["id"] for brand in brands}


@pytest.fixture()
def tshirt_category(client):
    response = client.get("/api/categories")
    assert response.status_code == 200
    return next(item for item in response.json() if item["slug"] == "t-shirts")
