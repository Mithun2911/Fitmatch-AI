"""Admin endpoints: manage brands, products and size-chart measurements."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, HTTPException
from sqlalchemy import case, func, select
from sqlalchemy.exc import IntegrityError

from app.api.deps import AdminUser, DbSession
from app.models import (
    Brand,
    BrandSizeChart,
    ClothingCategory,
    Product,
    Recommendation,
    User,
)
from app.schemas import BrandInput, ProductInput, SizeChartInput, SizeChartUpdate
from app.services.fit_reference import fit_label, normalise_fit_key

router = APIRouter(prefix="/admin", tags=["admin"])


def _slugify(value: str) -> str:
    cleaned = "".join(char if char.isalnum() else "-" for char in value.strip().lower())
    return "-".join(part for part in cleaned.split("-") if part)


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="verified_at must be an ISO date (YYYY-MM-DD).") from exc


def _chart_payload(row: BrandSizeChart) -> dict:
    return {
        "id": row.id,
        "brand_id": row.brand_id,
        "brand_name": row.brand.name if row.brand else "",
        "category_id": row.category_id,
        "category_name": row.category.name if row.category else "",
        "size_label": row.size_label,
        "size_order": row.size_order,
        "fit_type": row.fit_type,
        "fit_label": fit_label(row.fit_type),
        "gender": row.gender,
        "chest_cm": row.chest_cm,
        "waist_cm": row.waist_cm,
        "shoulder_cm": row.shoulder_cm,
        "sleeve_cm": row.sleeve_cm,
        "garment_length_cm": row.garment_length_cm,
        "measurement_type": row.measurement_type,
        "data_quality": row.data_quality,
        "source_url": row.source_url,
        "notes": row.notes,
        "verified_at": str(row.verified_at) if row.verified_at else None,
    }


# --------------------------------------------------------------------------- #
# Summary
# --------------------------------------------------------------------------- #
@router.get("/summary")
def admin_summary(db: DbSession, _admin: AdminUser) -> dict:
    chart_rows = db.scalar(select(func.count(BrandSizeChart.id))) or 0
    by_quality = dict(
        db.execute(
            select(BrandSizeChart.data_quality, func.count(BrandSizeChart.id)).group_by(
                BrandSizeChart.data_quality
            )
        ).all()
    )
    brands_with_charts = set(db.scalars(select(BrandSizeChart.brand_id).distinct()).all())
    brands = db.scalars(select(Brand).order_by(Brand.name)).all()
    incomplete = db.scalar(
        select(func.count(BrandSizeChart.id)).where(
            (BrandSizeChart.chest_cm.is_(None))
            | (BrandSizeChart.shoulder_cm.is_(None))
            | (BrandSizeChart.garment_length_cm.is_(None))
        )
    ) or 0
    return {
        "brands": len(brands),
        "categories": db.scalar(select(func.count(ClothingCategory.id))) or 0,
        "chart_rows": chart_rows,
        "products": db.scalar(select(func.count(Product.id))) or 0,
        "users": db.scalar(select(func.count(User.id))) or 0,
        "recommendations": db.scalar(select(func.count(Recommendation.id))) or 0,
        "rows_by_quality": {
            "verified": int(by_quality.get("verified", 0)),
            "illustrative_sample": int(by_quality.get("illustrative_sample", 0)),
            "unavailable": int(by_quality.get("unavailable", 0)),
        },
        "rows_missing_measurements": int(incomplete),
        "brands_without_charts": [brand.name for brand in brands if brand.id not in brands_with_charts],
        "verified_share": round(
            (int(by_quality.get("verified", 0)) / chart_rows) if chart_rows else 0.0, 3
        ),
    }


# --------------------------------------------------------------------------- #
# Brands
# --------------------------------------------------------------------------- #
@router.post("/brands", status_code=201)
def create_brand(payload: BrandInput, db: DbSession, _admin: AdminUser) -> dict:
    slug = _slugify(payload.name)
    if db.scalar(select(Brand).where(Brand.slug == slug)) is not None:
        raise HTTPException(status_code=409, detail="A brand with that name already exists.")
    brand = Brand(
        name=payload.name.strip(),
        slug=slug,
        country=payload.country,
        website=payload.website,
        notes=payload.notes,
    )
    db.add(brand)
    db.commit()
    db.refresh(brand)
    return {"id": brand.id, "name": brand.name, "slug": brand.slug, "country": brand.country,
            "website": brand.website, "notes": brand.notes}


@router.put("/brands/{brand_id}")
def update_brand(brand_id: int, payload: BrandInput, db: DbSession, _admin: AdminUser) -> dict:
    brand = db.get(Brand, brand_id)
    if brand is None:
        raise HTTPException(status_code=404, detail="Brand not found.")
    brand.name = payload.name.strip()
    brand.country = payload.country
    brand.website = payload.website
    brand.notes = payload.notes
    db.commit()
    db.refresh(brand)
    return {"id": brand.id, "name": brand.name, "slug": brand.slug, "country": brand.country,
            "website": brand.website, "notes": brand.notes}


@router.delete("/brands/{brand_id}", status_code=204)
def delete_brand(brand_id: int, db: DbSession, _admin: AdminUser):
    brand = db.get(Brand, brand_id)
    if brand is None:
        raise HTTPException(status_code=404, detail="Brand not found.")
    db.delete(brand)
    db.commit()
    return None


# --------------------------------------------------------------------------- #
# Size charts
# --------------------------------------------------------------------------- #
@router.get("/size-charts")
def list_size_charts(
    db: DbSession,
    _admin: AdminUser,
    brand_id: int | None = None,
    category_id: int | None = None,
    data_quality: str | None = None,
) -> list[dict]:
    statement = select(BrandSizeChart).order_by(
        BrandSizeChart.brand_id, BrandSizeChart.category_id, BrandSizeChart.fit_type,
        BrandSizeChart.size_order,
    )
    if brand_id is not None:
        statement = statement.where(BrandSizeChart.brand_id == brand_id)
    if category_id is not None:
        statement = statement.where(BrandSizeChart.category_id == category_id)
    if data_quality:
        statement = statement.where(BrandSizeChart.data_quality == data_quality)
    return [_chart_payload(row) for row in db.scalars(statement).all()]


@router.post("/size-charts", status_code=201)
def create_size_chart(payload: SizeChartInput, db: DbSession, _admin: AdminUser) -> dict:
    if db.get(Brand, payload.brand_id) is None:
        raise HTTPException(status_code=404, detail="Brand not found.")
    if db.get(ClothingCategory, payload.category_id) is None:
        raise HTTPException(status_code=404, detail="Clothing category not found.")

    row = BrandSizeChart(
        brand_id=payload.brand_id,
        category_id=payload.category_id,
        size_label=payload.size_label.strip().upper(),
        size_order=payload.size_order,
        fit_type=normalise_fit_key(payload.fit_type),
        gender=payload.gender,
        chest_cm=payload.chest_cm,
        waist_cm=payload.waist_cm,
        shoulder_cm=payload.shoulder_cm,
        sleeve_cm=payload.sleeve_cm,
        garment_length_cm=payload.garment_length_cm,
        measurement_type=payload.measurement_type,
        data_quality=payload.data_quality,
        source_url=payload.source_url,
        notes=payload.notes,
        verified_at=_parse_date(payload.verified_at),
    )
    db.add(row)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="This brand, category, fit and size already has a row. Edit it instead.",
        ) from exc
    db.refresh(row)
    return _chart_payload(row)


@router.post("/size-charts/bulk", status_code=201)
def bulk_create_size_charts(
    payload: list[SizeChartInput], db: DbSession, _admin: AdminUser
) -> dict:
    created, skipped = 0, []
    for item in payload:
        exists = db.scalar(
            select(BrandSizeChart.id).where(
                BrandSizeChart.brand_id == item.brand_id,
                BrandSizeChart.category_id == item.category_id,
                BrandSizeChart.fit_type == normalise_fit_key(item.fit_type),
                BrandSizeChart.size_label == item.size_label.strip().upper(),
                BrandSizeChart.gender == item.gender,
            )
        )
        if exists:
            skipped.append(f"{item.size_label}/{item.fit_type}")
            continue
        db.add(
            BrandSizeChart(
                brand_id=item.brand_id,
                category_id=item.category_id,
                size_label=item.size_label.strip().upper(),
                size_order=item.size_order,
                fit_type=normalise_fit_key(item.fit_type),
                gender=item.gender,
                chest_cm=item.chest_cm,
                waist_cm=item.waist_cm,
                shoulder_cm=item.shoulder_cm,
                sleeve_cm=item.sleeve_cm,
                garment_length_cm=item.garment_length_cm,
                measurement_type=item.measurement_type,
                data_quality=item.data_quality,
                source_url=item.source_url,
                notes=item.notes,
                verified_at=_parse_date(item.verified_at),
            )
        )
        created += 1
    db.commit()
    return {"created": created, "skipped": skipped}


@router.put("/size-charts/{chart_id}")
def update_size_chart(
    chart_id: int, payload: SizeChartUpdate, db: DbSession, _admin: AdminUser
) -> dict:
    row = db.get(BrandSizeChart, chart_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Size chart row not found.")

    data = payload.model_dump(exclude_unset=True)
    if "verified_at" in data:
        row.verified_at = _parse_date(data.pop("verified_at"))
    if "fit_type" in data and data["fit_type"]:
        data["fit_type"] = normalise_fit_key(data["fit_type"])
    if "size_label" in data and data["size_label"]:
        data["size_label"] = data["size_label"].strip().upper()
    for field, value in data.items():
        setattr(row, field, value)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="That size label already exists for this fit.") from exc
    db.refresh(row)
    return _chart_payload(row)


@router.delete("/size-charts/{chart_id}", status_code=204)
def delete_size_chart(chart_id: int, db: DbSession, _admin: AdminUser):
    row = db.get(BrandSizeChart, chart_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Size chart row not found.")
    db.delete(row)
    db.commit()
    return None


@router.get("/quality")
def data_quality_report(db: DbSession, _admin: AdminUser) -> dict:
    per_brand = db.execute(
        select(
            Brand.name,
            func.count(BrandSizeChart.id),
            func.sum(case((BrandSizeChart.data_quality == "verified", 1), else_=0)),
        )
        .join(BrandSizeChart, BrandSizeChart.brand_id == Brand.id)
        .group_by(Brand.name)
        .order_by(Brand.name)
    ).all()
    return {
        "brands": [
            {"brand": name, "rows": int(rows), "verified_rows": int(verified or 0)}
            for name, rows, verified in per_brand
        ],
        "note": (
            "Rows marked illustrative_sample are FitMatch's documented sample grid, not "
            "official brand measurements. Replace them with verified rows and a source URL."
        ),
    }


# --------------------------------------------------------------------------- #
# Products
# --------------------------------------------------------------------------- #
@router.post("/products", status_code=201)
def create_product(payload: ProductInput, db: DbSession, _admin: AdminUser) -> dict:
    if db.get(Brand, payload.brand_id) is None:
        raise HTTPException(status_code=404, detail="Brand not found.")
    if db.get(ClothingCategory, payload.category_id) is None:
        raise HTTPException(status_code=404, detail="Clothing category not found.")
    product = Product(
        brand_id=payload.brand_id,
        category_id=payload.category_id,
        name=payload.name.strip(),
        fit_type=normalise_fit_key(payload.fit_type),
        product_url=payload.product_url,
    )
    db.add(product)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="That product already exists.") from exc
    db.refresh(product)
    return {"id": product.id, "name": product.name, "fit_type": product.fit_type}


@router.delete("/products/{product_id}", status_code=204)
def delete_product(product_id: int, db: DbSession, _admin: AdminUser):
    product = db.get(Product, product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found.")
    db.delete(product)
    db.commit()
    return None
