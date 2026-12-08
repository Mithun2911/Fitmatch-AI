"""ORM models. Importing this package registers every table on ``Base.metadata``."""

from app.models.catalog import Brand, BrandSizeChart, ClothingCategory, Product
from app.models.recommendation import (
    Recommendation,
    RecommendationFeedback,
    SavedRecommendation,
)
from app.models.user import (
    MeasurementHistory,
    SavedBrand,
    User,
    UserFitPreference,
    UserMeasurements,
)

__all__ = [
    "Brand",
    "BrandSizeChart",
    "ClothingCategory",
    "Product",
    "MeasurementHistory",
    "Recommendation",
    "RecommendationFeedback",
    "SavedBrand",
    "SavedRecommendation",
    "User",
    "UserFitPreference",
    "UserMeasurements",
]
