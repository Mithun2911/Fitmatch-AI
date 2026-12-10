"""Pydantic request/response schemas."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, field_validator, model_validator

from app.services.fit_reference import FIT_KEYS, normalise_fit_key

Unit = Literal["in", "cm"]
Gender = Literal["men", "women", "unisex"]

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")


def _validate_email(value: str) -> str:
    cleaned = (value or "").strip().lower()
    if not EMAIL_PATTERN.match(cleaned):
        raise ValueError("Enter a valid email address.")
    return cleaned


#: Simple, dependency-free email type (pydantic's EmailStr needs an extra package).
Email = Annotated[str, AfterValidator(_validate_email)]


# --------------------------------------------------------------------------- #
# Auth
# --------------------------------------------------------------------------- #
class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: Email
    password: str = Field(min_length=8, max_length=128)
    country: str | None = Field(default=None, max_length=80)
    preferred_unit: Unit = "in"
    gender: Gender = "men"
    age: int | None = Field(default=None, ge=13, le=110)

    @field_validator("name")
    @classmethod
    def _strip_name(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Please enter your name (at least 2 characters).")
        return cleaned

    @field_validator("password")
    @classmethod
    def _password_strength(cls, value: str) -> str:
        if len(value) >= 8 and not any(c.isdigit() for c in value):
            raise ValueError("Use at least 8 characters including one number.")
        return value


class LoginRequest(BaseModel):
    email: Email
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: "UserResponse"


# --------------------------------------------------------------------------- #
# Users
# --------------------------------------------------------------------------- #
class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: Email
    age: int | None = None
    gender: str
    country: str | None = None
    preferred_unit: str
    is_admin: bool
    created_at: datetime | None = None


class ProfileUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    age: int | None = Field(default=None, ge=13, le=110)
    country: str | None = Field(default=None, max_length=80)
    gender: Gender | None = None
    preferred_unit: Unit | None = None


class FitPreferenceInput(BaseModel):
    preferred_fit: str = "regular"
    preferred_ease_cm: float | None = Field(default=None, ge=-5, le=40)

    @field_validator("preferred_fit")
    @classmethod
    def _valid_fit(cls, value: str) -> str:
        key = normalise_fit_key(value)
        if key not in FIT_KEYS:
            raise ValueError("Unknown fit type.")
        return key


class FitPreferenceResponse(BaseModel):
    preferred_fit: str
    preferred_fit_label: str
    preferred_ease_cm: float | None = None
    updated_at: datetime | None = None


# --------------------------------------------------------------------------- #
# Measurements
# --------------------------------------------------------------------------- #
class MeasurementInput(BaseModel):
    """Body measurements in the user's chosen unit. All fields optional."""

    unit: Unit | None = None
    chest: float | None = Field(default=None, gt=0, le=250)
    shoulder: float | None = Field(default=None, gt=0, le=120)
    waist: float | None = Field(default=None, gt=0, le=250)
    hip: float | None = Field(default=None, gt=0, le=260)
    neck: float | None = Field(default=None, gt=0, le=90)
    sleeve: float | None = Field(default=None, gt=0, le=150)
    height: float | None = Field(default=None, gt=0, le=300)
    weight: float | None = Field(default=None, gt=0, le=400)


class MeasurementResponse(BaseModel):
    unit: str
    values: dict[str, float | None]
    values_cm: dict[str, float | None]
    completeness: float
    missing: list[str]
    updated_at: datetime | None = None


class MeasurementHistoryItem(BaseModel):
    id: int
    recorded_at: datetime | None
    source: str
    values: dict[str, float | None]


# --------------------------------------------------------------------------- #
# Catalog
# --------------------------------------------------------------------------- #
class BrandResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    country: str | None = None
    website: str | None = None
    notes: str | None = None


class BrandSummary(BrandResponse):
    categories_supported: int = 0
    sizes_covered: int = 0
    verified_rows: int = 0
    sample_rows: int = 0
    data_quality: str = "illustrative_sample"


class CategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    description: str | None = None
    measurement_note: str | None = None


class ProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    fit_type: str
    fit_label: str
    category_id: int
    brand_id: int
    product_url: str | None = None


class SizeChartRowResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    size_label: str
    size_order: int
    fit_type: str
    fit_label: str
    chest_cm: float | None = None
    waist_cm: float | None = None
    shoulder_cm: float | None = None
    sleeve_cm: float | None = None
    garment_length_cm: float | None = None
    measurement_type: str
    data_quality: str
    source_url: str | None = None
    notes: str | None = None
    verified_at: Any = None


class SizeChartGroup(BaseModel):
    fit_type: str
    fit_label: str
    rows: list[SizeChartRowResponse]


# --------------------------------------------------------------------------- #
# Recommendations
# --------------------------------------------------------------------------- #
class RecommendationRequest(BaseModel):
    brand_id: int | None = None
    brand_slug: str | None = None
    category_id: int | None = None
    category_slug: str | None = None
    fit_type: str | None = None
    preferred_fit: str | None = None
    save: bool = True


class QuickFitRequest(BaseModel):
    """The signup-free check: two body numbers and a brand, nothing else."""

    chest: float = Field(gt=0, le=250, description="Chest circumference around the fullest part.")
    waist: float | None = Field(default=None, gt=0, le=250)
    unit: Unit = "in"
    brand_id: int | None = None
    brand_slug: str | None = None
    category_id: int | None = None
    category_slug: str | None = None
    gender: Gender = "men"

    @model_validator(mode="after")
    def _plausible_inputs(self) -> "QuickFitRequest":
        if self.brand_id is None and not (self.brand_slug or "").strip():
            raise ValueError("Choose a brand to check against.")
        limits = (20.0, 80.0) if self.unit == "in" else (50.0, 200.0)
        label = "inches" if self.unit == "in" else "centimetres"
        if not limits[0] <= self.chest <= limits[1]:
            raise ValueError(
                f"Chest must be between {limits[0]:g} and {limits[1]:g} {label}. "
                "Check the unit you measured in."
            )
        if self.waist is not None and not limits[0] <= self.waist <= limits[1]:
            raise ValueError(
                f"Waist must be between {limits[0]:g} and {limits[1]:g} {label}, "
                "or left empty."
            )
        return self


class CompareRequest(BaseModel):
    brand_ids: list[int] = Field(default_factory=list, max_length=8)
    category_id: int | None = None
    category_slug: str | None = None
    preferred_fit: str | None = None
    current_brand_id: int | None = None
    current_size: str | None = None
    current_fit_experience: str | None = None


class FeedbackRequest(BaseModel):
    verdict: Literal["perfect", "slightly_tight", "too_tight", "slightly_loose", "too_loose"]
    notes: str | None = Field(default=None, max_length=1000)


class SavedBrandInput(BaseModel):
    brand_id: int
    category_id: int | None = None
    current_size: str | None = Field(default=None, max_length=16)
    fit_experience: str | None = Field(default=None, max_length=32)


class SavedBrandResponse(BaseModel):
    id: int
    brand_id: int
    brand_name: str
    category_id: int | None = None
    category_name: str | None = None
    current_size: str | None = None
    fit_experience: str | None = None


class RecommendationResponse(BaseModel):
    id: int
    created_at: datetime | None
    brand_id: int
    brand_name: str
    category_id: int
    category_name: str
    product_id: int | None
    recommended_size: str
    recommended_fit: str
    compatibility_score: float
    confidence: int
    confidence_label: str
    data_quality: str
    explanation: str
    saved: bool = False
    feedback: str | None = None
    result: dict


# --------------------------------------------------------------------------- #
# Admin
# --------------------------------------------------------------------------- #
class BrandInput(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    country: str | None = Field(default=None, max_length=80)
    website: str | None = Field(default=None, max_length=255)
    notes: str | None = Field(default=None, max_length=2000)


class ProductInput(BaseModel):
    brand_id: int
    category_id: int
    name: str = Field(min_length=1, max_length=160)
    fit_type: str = "regular"
    product_url: str | None = Field(default=None, max_length=500)


class SizeChartInput(BaseModel):
    brand_id: int
    category_id: int
    size_label: str = Field(min_length=1, max_length=16)
    fit_type: str = "regular"
    size_order: int = 0
    gender: str = "men"
    chest_cm: float | None = Field(default=None, ge=0, le=300)
    waist_cm: float | None = Field(default=None, ge=0, le=300)
    shoulder_cm: float | None = Field(default=None, ge=0, le=150)
    sleeve_cm: float | None = Field(default=None, ge=0, le=150)
    garment_length_cm: float | None = Field(default=None, ge=0, le=200)
    measurement_type: Literal["finished", "body"] = "finished"
    data_quality: Literal["verified", "illustrative_sample", "unavailable"] = "illustrative_sample"
    source_url: str | None = Field(default=None, max_length=500)
    notes: str | None = Field(default=None, max_length=2000)
    verified_at: str | None = None


class SizeChartUpdate(BaseModel):
    size_label: str | None = Field(default=None, min_length=1, max_length=16)
    fit_type: str | None = None
    size_order: int | None = None
    chest_cm: float | None = Field(default=None, ge=0, le=300)
    waist_cm: float | None = Field(default=None, ge=0, le=300)
    shoulder_cm: float | None = Field(default=None, ge=0, le=150)
    sleeve_cm: float | None = Field(default=None, ge=0, le=150)
    garment_length_cm: float | None = Field(default=None, ge=0, le=200)
    measurement_type: Literal["finished", "body"] | None = None
    data_quality: Literal["verified", "illustrative_sample", "unavailable"] | None = None
    source_url: str | None = Field(default=None, max_length=500)
    notes: str | None = Field(default=None, max_length=2000)
    verified_at: str | None = None


TokenResponse.model_rebuild()
