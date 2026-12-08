"""Idempotent seeding of the illustrative sample catalog and the admin account."""

from __future__ import annotations

import json
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import PROJECT_DIR, settings
from app.core.security import hash_password
from app.models import (
    Brand,
    BrandSizeChart,
    ClothingCategory,
    Product,
    User,
    UserFitPreference,
    UserMeasurements,
)

SEED_FILE = PROJECT_DIR / "database" / "seed" / "fitmatch_seed.json"

ROW_NOTES = (
    "Illustrative sample measurement derived from FitMatch's documented base grid. "
    "Not an official brand size chart — replace with a verified source."
)


def load_seed_data(path: Path | None = None) -> dict:
    with Path(path or SEED_FILE).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _ensure_categories(db: Session, data: dict) -> int:
    created = 0
    for entry in data["categories"]:
        existing = db.scalar(select(ClothingCategory).where(ClothingCategory.slug == entry["slug"]))
        if existing is None:
            db.add(
                ClothingCategory(
                    name=entry["name"],
                    slug=entry["slug"],
                    description=entry.get("description"),
                    measurement_note=entry.get("measurement_note"),
                    sort_order=entry.get("sort_order", 0),
                )
            )
            created += 1
    db.commit()
    return created


def _ensure_brands(db: Session, data: dict) -> int:
    created = 0
    for entry in data["brands"]:
        existing = db.scalar(select(Brand).where(Brand.slug == entry["slug"]))
        if existing is None:
            db.add(
                Brand(
                    name=entry["name"],
                    slug=entry["slug"],
                    country=entry.get("country"),
                    website=entry.get("website"),
                    notes=(
                        "Sample catalog entry. Measurements in this database are flagged "
                        "illustrative_sample until an admin verifies them."
                    ),
                )
            )
            created += 1
    db.commit()
    return created


def _ensure_admin(db: Session) -> bool:
    existing = db.scalar(select(User).where(func.lower(User.email) == settings.admin_email.lower()))
    if existing is not None:
        if not existing.is_admin:
            existing.is_admin = True
            db.commit()
        return False
    admin = User(
        name="FitMatch Admin",
        email=settings.admin_email.lower(),
        password_hash=hash_password(settings.admin_password),
        country="India",
        preferred_unit="in",
        gender="men",
        is_admin=True,
    )
    db.add(admin)
    db.flush()
    db.add(UserMeasurements(user_id=admin.id))
    db.add(UserFitPreference(user_id=admin.id, preferred_fit="regular"))
    db.commit()
    return True


def _seed_charts(db: Session, data: dict) -> int:
    grid = data["base_grid"]
    sizes = grid["sizes"]
    brands = {brand.slug: brand for brand in db.scalars(select(Brand)).all()}
    categories = {category.slug: category for category in db.scalars(select(ClothingCategory)).all()}
    brand_profiles = {entry["slug"]: entry for entry in data["brands"]}
    fit_deltas = {key: value for key, value in data["fit_delta"].items() if not key.startswith("_")}

    created = 0
    for brand_slug, brand_profile in brand_profiles.items():
        brand = brands.get(brand_slug)
        if brand is None:
            continue
        for category_slug, category_profile in data["category_profile"].items():
            category = categories.get(category_slug)
            if category is None:
                continue

            has_rows = db.scalar(
                select(func.count(BrandSizeChart.id)).where(
                    BrandSizeChart.brand_id == brand.id,
                    BrandSizeChart.category_id == category.id,
                )
            )
            if has_rows:
                continue

            fit_keys = ["regular", brand_profile["signature_fit"]]
            for fit_key in dict.fromkeys(fit_keys):
                delta = fit_deltas.get(fit_key, fit_deltas["regular"])
                for index, size_label in enumerate(sizes):
                    chest = (
                        grid["chest_cm"][index] * float(brand_profile["chest_scale"])
                        + category_profile["chest_delta"]
                        + delta["chest"]
                    )
                    waist = (
                        grid["waist_cm"][index] * float(brand_profile["chest_scale"])
                        + category_profile["waist_delta"]
                        + delta["waist"]
                    )
                    shoulder = (
                        grid["shoulder_cm"][index]
                        + float(brand_profile["shoulder_delta"])
                        + category_profile["shoulder_delta"]
                        + delta["shoulder"]
                    )
                    length = (
                        grid["length_cm"][index]
                        + float(brand_profile["length_delta"])
                        + category_profile["length_delta"]
                        + delta["length"]
                    )
                    sleeve = category_profile["sleeve_cm"] + index * 1.0 + delta["sleeve"]

                    db.add(
                        BrandSizeChart(
                            brand_id=brand.id,
                            category_id=category.id,
                            size_label=size_label,
                            size_order=index,
                            fit_type=fit_key,
                            gender="men",
                            chest_cm=round(chest, 1),
                            waist_cm=round(waist, 1),
                            shoulder_cm=round(shoulder, 1),
                            sleeve_cm=round(sleeve, 1),
                            garment_length_cm=round(length, 1),
                            measurement_type="finished",
                            data_quality="illustrative_sample",
                            source_url=None,
                            notes=ROW_NOTES,
                            verified_at=None,
                        )
                    )
                    created += 1
    db.commit()
    return created


def _seed_products(db: Session, data: dict) -> int:
    brands = {brand.slug: brand for brand in db.scalars(select(Brand)).all()}
    categories = {category.slug: category for category in db.scalars(select(ClothingCategory)).all()}
    brand_profiles = {entry["slug"]: entry for entry in data["brands"]}
    existing = db.scalar(select(func.count(Product.id))) or 0
    if existing:
        return 0

    created = 0
    for brand_slug, brand_profile in brand_profiles.items():
        brand = brands.get(brand_slug)
        if brand is None:
            continue
        for category_slug, names in data["product_names"].items():
            category = categories.get(category_slug)
            if category is None:
                continue
            fits = ["regular", brand_profile["signature_fit"]]
            for index, name in enumerate(names):
                db.add(
                    Product(
                        brand_id=brand.id,
                        category_id=category.id,
                        name=f"{name}",
                        fit_type=fits[min(index, len(fits) - 1)],
                        gender="men",
                        product_url=None,
                    )
                )
                created += 1
    db.commit()
    return created


def seed_all(db: Session, force: bool = False) -> dict:
    """Create the sample catalog, admin account and (optionally) reset charts."""
    if not SEED_FILE.exists():
        return {"seeded": False, "reason": f"Seed file not found: {SEED_FILE}"}

    data = load_seed_data()

    if force:
        db.query(BrandSizeChart).delete()
        db.commit()

    summary = {
        "seeded": True,
        "categories_created": _ensure_categories(db, data),
        "brands_created": _ensure_brands(db, data),
        "admin_created": _ensure_admin(db),
        "chart_rows_created": _seed_charts(db, data),
        "products_created": _seed_products(db, data),
        "disclaimer": data.get("disclaimer"),
    }
    return summary
