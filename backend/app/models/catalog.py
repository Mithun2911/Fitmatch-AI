"""Brand catalog: brands, clothing categories, products and size charts.

Garment measurements are *finished garment measurements* (the actual garment
lying flat, doubled for circumferences), in centimetres — never body
measurements, and never another brand's size label.
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

# How trustworthy a measurement row is. Never upgraded by hand-waving.
DATA_QUALITY = ("verified", "illustrative_sample", "unavailable")
MEASUREMENT_TYPES = ("finished", "body")


class Brand(Base):
    __tablename__ = "brands"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(80), nullable=False, unique=True)
    slug: Mapped[str] = mapped_column(String(80), nullable=False, unique=True, index=True)
    country: Mapped[str | None] = mapped_column(String(80))
    website: Mapped[str | None] = mapped_column(String(255))
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    size_charts: Mapped[list[BrandSizeChart]] = relationship(
        back_populates="brand", cascade="all, delete-orphan"
    )
    products: Mapped[list[Product]] = relationship(back_populates="brand", cascade="all, delete-orphan")
    saved_by: Mapped[list["object"]] = relationship("SavedBrand", back_populates="brand")  # noqa: F821


class ClothingCategory(Base):
    __tablename__ = "clothing_categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(80), nullable=False, unique=True)
    slug: Mapped[str] = mapped_column(String(80), nullable=False, unique=True, index=True)
    description: Mapped[str | None] = mapped_column(Text)
    measurement_note: Mapped[str | None] = mapped_column(Text)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    size_charts: Mapped[list[BrandSizeChart]] = relationship(back_populates="category")
    products: Mapped[list[Product]] = relationship(back_populates="category")


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (
        UniqueConstraint("brand_id", "category_id", "name", "fit_type", name="uq_product_identity"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    brand_id: Mapped[int] = mapped_column(ForeignKey("brands.id", ondelete="CASCADE"), nullable=False)
    category_id: Mapped[int] = mapped_column(
        ForeignKey("clothing_categories.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    fit_type: Mapped[str] = mapped_column(String(24), default="regular", nullable=False)
    gender: Mapped[str] = mapped_column(String(16), default="men", nullable=False)
    product_url: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    brand: Mapped[Brand] = relationship(back_populates="products")
    category: Mapped[ClothingCategory] = relationship(back_populates="products")


class BrandSizeChart(Base):
    """One row = one size label for one brand + category + fit."""

    __tablename__ = "brand_size_charts"
    __table_args__ = (
        UniqueConstraint(
            "brand_id", "category_id", "fit_type", "size_label", "gender",
            name="uq_size_chart_row",
        ),
        CheckConstraint("data_quality IN ('verified','illustrative_sample','unavailable')",
                        name="ck_chart_quality"),
        CheckConstraint("measurement_type IN ('finished','body')", name="ck_chart_measure_type"),
        Index("ix_size_chart_lookup", "brand_id", "category_id", "gender"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    brand_id: Mapped[int] = mapped_column(ForeignKey("brands.id", ondelete="CASCADE"), nullable=False)
    category_id: Mapped[int] = mapped_column(
        ForeignKey("clothing_categories.id", ondelete="CASCADE"), nullable=False
    )
    size_label: Mapped[str] = mapped_column(String(16), nullable=False)
    size_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    fit_type: Mapped[str] = mapped_column(String(24), default="regular", nullable=False)
    gender: Mapped[str] = mapped_column(String(16), default="men", nullable=False)

    # Finished garment measurements, centimetres. Circumferences (chest, waist)
    # are full circumferences; shoulder and length are flat measurements.
    chest_cm: Mapped[float | None] = mapped_column(Float)
    waist_cm: Mapped[float | None] = mapped_column(Float)
    shoulder_cm: Mapped[float | None] = mapped_column(Float)
    sleeve_cm: Mapped[float | None] = mapped_column(Float)
    garment_length_cm: Mapped[float | None] = mapped_column(Float)

    measurement_type: Mapped[str] = mapped_column(String(16), default="finished", nullable=False)
    data_quality: Mapped[str] = mapped_column(String(24), default="illustrative_sample", nullable=False)
    source_url: Mapped[str | None] = mapped_column(String(500))
    notes: Mapped[str | None] = mapped_column(Text)
    verified_at: Mapped[date | None] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    brand: Mapped[Brand] = relationship(back_populates="size_charts")
    category: Mapped[ClothingCategory] = relationship(back_populates="size_charts")
