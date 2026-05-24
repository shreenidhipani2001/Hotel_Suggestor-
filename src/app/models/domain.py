from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, field_validator

from app.config import settings


class BudgetBand(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    UNKNOWN = "unknown"


class UserBudget(str, Enum):
    """Budget values accepted from user input (excludes unknown)."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class Restaurant(BaseModel):
    id: str
    name: str
    city: str
    area: str | None = None
    address: str | None = None
    cuisines: list[str] = Field(default_factory=list)
    rating: float
    estimated_cost: float | None = None
    budget_band: BudgetBand
    votes: int | None = None
    restaurant_type: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    @property
    def location(self) -> str:
        """Canonical city for display and filtering."""
        return self.city


class FilterCriteria(BaseModel):
    """Query criteria passed to the restaurant repository."""

    city: str | None = None
    budget_band: BudgetBand | None = None
    cuisine: str | None = None
    min_rating: float | None = None


class UserPreferences(BaseModel):
    """Validated user input for recommendation requests."""

    location: str = Field(..., description="City or area, e.g. Bangalore or Koramangala")
    budget: UserBudget
    cuisine: str
    min_rating: float = Field(default_factory=lambda: settings.default_min_rating)
    additional_preferences: str | None = Field(
        default=None,
        description="Free-text preferences; not used for structural filtering (P3 LLM only)",
    )
    top_k: int = Field(default=5, description="Number of recommendations to return after LLM ranking")

    @field_validator("location", "cuisine")
    @classmethod
    def strip_and_require_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("must not be empty")
        return cleaned

    @field_validator("min_rating")
    @classmethod
    def validate_min_rating(cls, value: float) -> float:
        if value < 0 or value > 5:
            raise ValueError("min_rating must be between 0 and 5")
        return value

    @field_validator("top_k")
    @classmethod
    def clamp_top_k(cls, value: int) -> int:
        return min(max(value, 1), settings.max_top_k)

    @field_validator("additional_preferences")
    @classmethod
    def normalize_additional_preferences(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class FilterResult(BaseModel):
    """Output of deterministic filtering before LLM invocation."""

    candidates: list[Restaurant]
    total_before_cap: int
    applied_filters: dict[str, Any]
    message: str | None = None

    model_config = {"arbitrary_types_allowed": True}


class LLMMessage(BaseModel):
    role: str
    content: str


class ParsedRecommendationItem(BaseModel):
    restaurant_id: str
    rank: int
    explanation: str


class ParsedLLMResponse(BaseModel):
    summary: str | None = None
    recommendations: list[ParsedRecommendationItem] = Field(default_factory=list)


class Recommendation(BaseModel):
    restaurant: Restaurant
    rank: int
    explanation: str


class RecommendationResponse(BaseModel):
    summary: str | None = None
    recommendations: list[Recommendation] = Field(default_factory=list)
    meta: dict[str, Any] = Field(default_factory=dict)

    model_config = {"arbitrary_types_allowed": True}
