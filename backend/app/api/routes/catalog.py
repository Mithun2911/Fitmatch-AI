"""Public catalog: brands, categories, products, size charts and the fit guide."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import case, func, select

from app.api.deps import DbSession, resolve_category
from app.models import Brand, BrandSizeChart, ClothingCategory, Product
from app.schemas import (
    BrandSummary,
    CategoryResponse,
    ProductResponse,
    SizeChartGroup,
    SizeChartRowResponse,
)
from app.services.fit_reference import (
    CATEGORY_NOTE,
    FIT_GUIDE,
    FIT_GUIDE_MAP,
    fit_label,
    normalise_fit_key,
)

router = APIRouter(tags=["catalog"])


def _brand_quality(verified: int, sample: int) -> str:
    if verified and not sample:
        return "verified"
    if verified:
        return "mixed"
    return "illustrative_sample"


@router.get("/brands", response_model=list[BrandSummary])
def list_brands(db: DbSession) -> list[BrandSummary]:
    brands = db.scalars(select(Brand).order_by(Brand.name)).all()
    stats = {
        brand_id: (categories, rows, verified, sample)
        for brand_id, categories, rows, verified, sample in db.execute(
            select(
                BrandSizeChart.brand_id,
                func.count(func.distinct(BrandSizeChart.category_id)),
                func.count(BrandSizeChart.id),
                func.sum(case((BrandSizeChart.data_quality == "verified", 1), else_=0)),
                func.sum(case((BrandSizeChart.data_quality == "illustrative_sample", 1), else_=0)),
            ).group_by(BrandSizeChart.brand_id)
        ).all()
    }

    summaries: list[BrandSummary] = []
    for brand in brands:
        categories, rows, verified, sample = stats.get(brand.id, (0, 0, 0, 0))
        verified = int(verified or 0)
        sample = int(sample or 0)
        summaries.append(
            BrandSummary(
                id=brand.id,
                name=brand.name,
                slug=brand.slug,
                country=brand.country,
                website=brand.website,
                notes=brand.notes,
                categories_supported=int(categories or 0),
                sizes_covered=int(rows or 0),
                verified_rows=verified,
                sample_rows=sample,
                data_quality=_brand_quality(verified, sample),
            )
        )
    return summaries


@router.get("/categories", response_model=list[CategoryResponse])
def list_categories(db: DbSession) -> list[ClothingCategory]:
    return list(db.scalars(select(ClothingCategory).order_by(ClothingCategory.sort_order)).all())


@router.get("/products", response_model=list[ProductResponse])
def list_products(
    db: DbSession,
    brand_id: int | None = None,
    category_id: int | None = None,
    fit_type: str | None = None,
) -> list[ProductResponse]:
    statement = select(Product).order_by(Product.name)
    if brand_id is not None:
        statement = statement.where(Product.brand_id == brand_id)
    if category_id is not None:
        statement = statement.where(Product.category_id == category_id)
    if fit_type:
        statement = statement.where(Product.fit_type == normalise_fit_key(fit_type))
    products = db.scalars(statement).all()
    return [
        ProductResponse(
            id=product.id,
            name=product.name,
            fit_type=product.fit_type,
            fit_label=fit_label(product.fit_type),
            category_id=product.category_id,
            brand_id=product.brand_id,
            product_url=product.product_url,
        )
        for product in products
    ]


@router.get("/brands/{brand_id}/size-charts")
def brand_size_charts(
    brand_id: int,
    db: DbSession,
    category_slug: str | None = None,
    category_id: int | None = None,
    gender: str = Query(default="men"),
) -> dict:
    brand = db.get(Brand, brand_id)
    if brand is None:
        raise HTTPException(status_code=404, detail="Brand not found.")
    category = resolve_category(db, category_id, category_slug)

    rows = db.scalars(
        select(BrandSizeChart)
        .where(
            BrandSizeChart.brand_id == brand.id,
            BrandSizeChart.category_id == category.id,
            BrandSizeChart.gender.in_([gender, "unisex"]),
        )
        .order_by(BrandSizeChart.fit_type, BrandSizeChart.size_order)
    ).all()

    grouped: dict[str, list[SizeChartRowResponse]] = {}
    for row in rows:
        grouped.setdefault(row.fit_type, []).append(
            SizeChartRowResponse(
                id=row.id,
                size_label=row.size_label,
                size_order=row.size_order,
                fit_type=row.fit_type,
                fit_label=fit_label(row.fit_type),
                chest_cm=row.chest_cm,
                waist_cm=row.waist_cm,
                shoulder_cm=row.shoulder_cm,
                sleeve_cm=row.sleeve_cm,
                garment_length_cm=row.garment_length_cm,
                measurement_type=row.measurement_type,
                data_quality=row.data_quality,
                source_url=row.source_url,
                notes=row.notes,
                verified_at=row.verified_at,
            )
        )

    groups = [
        SizeChartGroup(fit_type=key, fit_label=fit_label(key), rows=value)
        for key, value in sorted(grouped.items())
    ]

    return {
        "brand": {"id": brand.id, "name": brand.name, "slug": brand.slug, "country": brand.country},
        "category": {"id": category.id, "name": category.name, "slug": category.slug},
        "data_available": bool(groups),
        "message": None if groups else (
            f"{brand.name} has no stored {category.name.lower()} measurements yet."
        ),
        "groups": groups,
        "data_quality": (
            "verified" if rows and all(row.data_quality == "verified" for row in rows)
            else "illustrative_sample" if rows else "unavailable"
        ),
    }


@router.get("/fit-guide")
def read_fit_guide() -> dict:
    return {
        "fits": list(FIT_GUIDE),
        "note": CATEGORY_NOTE,
        "disclaimer": (
            "These ranges are FitMatch heuristics used to translate centimetres into fit "
            "language. Brands label cuts inconsistently; the measurement comparison is what "
            "drives every recommendation."
        ),
    }


@router.get("/fit-guide/{fit_key}")
def read_fit(fit_key: str) -> dict:
    key = normalise_fit_key(fit_key)
    entry = FIT_GUIDE_MAP.get(key)
    if entry is None:
        raise HTTPException(status_code=404, detail="Unknown fit type.")
    return entry
