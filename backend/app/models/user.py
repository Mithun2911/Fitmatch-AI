"""User account, body measurements, fit preferences and saved brands.

All body and garment measurements are stored in centimetres. The API converts
to the user's preferred unit on the way out, so the database never holds a
mixed set of units.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

GENDERS = ("men", "women", "unisex")
UNITS = ("in", "cm")


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("preferred_unit IN ('in','cm')", name="ck_users_unit"),
        Index("ix_users_email_lower", "email"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    age: Mapped[int | None] = mapped_column(Integer)
    gender: Mapped[str] = mapped_column(String(16), default="men", nullable=False)
    country: Mapped[str | None] = mapped_column(String(80))
    preferred_unit: Mapped[str] = mapped_column(String(8), default="in", nullable=False)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    measurements: Mapped[UserMeasurements | None] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    fit_preference: Mapped[UserFitPreference | None] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    saved_brands: Mapped[list[SavedBrand]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class UserMeasurements(Base):
    """The user's *current* body measurements (one row per user)."""

    __tablename__ = "user_measurements"
    __table_args__ = (
        CheckConstraint("chest_cm IS NULL OR chest_cm BETWEEN 50 AND 200", name="ck_meas_chest"),
        CheckConstraint("waist_cm IS NULL OR waist_cm BETWEEN 40 AND 200", name="ck_meas_waist"),
        CheckConstraint("hip_cm IS NULL OR hip_cm BETWEEN 40 AND 210", name="ck_meas_hip"),
        CheckConstraint("shoulder_cm IS NULL OR shoulder_cm BETWEEN 25 AND 80", name="ck_meas_shoulder"),
        CheckConstraint("height_cm IS NULL OR height_cm BETWEEN 100 AND 250", name="ck_meas_height"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    chest_cm: Mapped[float | None] = mapped_column(Float)
    shoulder_cm: Mapped[float | None] = mapped_column(Float)
    waist_cm: Mapped[float | None] = mapped_column(Float)
    hip_cm: Mapped[float | None] = mapped_column(Float)
    neck_cm: Mapped[float | None] = mapped_column(Float)
    sleeve_cm: Mapped[float | None] = mapped_column(Float)
    height_cm: Mapped[float | None] = mapped_column(Float)
    weight_kg: Mapped[float | None] = mapped_column(Float)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    user: Mapped[User] = relationship(back_populates="measurements")


class MeasurementHistory(Base):
    """Append-only snapshot written every time measurements change."""

    __tablename__ = "measurement_history"
    __table_args__ = (Index("ix_measurement_history_user_time", "user_id", "recorded_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    chest_cm: Mapped[float | None] = mapped_column(Float)
    shoulder_cm: Mapped[float | None] = mapped_column(Float)
    waist_cm: Mapped[float | None] = mapped_column(Float)
    hip_cm: Mapped[float | None] = mapped_column(Float)
    neck_cm: Mapped[float | None] = mapped_column(Float)
    sleeve_cm: Mapped[float | None] = mapped_column(Float)
    height_cm: Mapped[float | None] = mapped_column(Float)
    weight_kg: Mapped[float | None] = mapped_column(Float)
    source: Mapped[str] = mapped_column(String(32), default="manual", nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class UserFitPreference(Base):
    __tablename__ = "user_fit_preferences"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    preferred_fit: Mapped[str] = mapped_column(String(24), default="regular", nullable=False)
    preferred_ease_cm: Mapped[float | None] = mapped_column(Float)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    user: Mapped[User] = relationship(back_populates="fit_preference")


class SavedBrand(Base):
    """A brand the user wears, with the size they currently buy there."""

    __tablename__ = "saved_brands"
    __table_args__ = (
        UniqueConstraint("user_id", "brand_id", "category_id", name="uq_saved_brand_scope"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    brand_id: Mapped[int] = mapped_column(ForeignKey("brands.id", ondelete="CASCADE"), nullable=False)
    category_id: Mapped[int | None] = mapped_column(ForeignKey("clothing_categories.id"))
    current_size: Mapped[str | None] = mapped_column(String(16))
    fit_experience: Mapped[str | None] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    user: Mapped[User] = relationship(back_populates="saved_brands")
    brand: Mapped["object"] = relationship("Brand", back_populates="saved_by")  # noqa: F821
    category: Mapped["object"] = relationship("ClothingCategory")  # noqa: F821
