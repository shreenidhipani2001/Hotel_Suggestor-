"""API Request/Response schemas."""

from pydantic import BaseModel
from app.models.domain import UserPreferences, RecommendationResponse

__all__ = ["UserPreferences", "RecommendationResponse", "HealthResponse"]


class HealthResponse(BaseModel):
    """Schema for service liveness and database status check."""
    status: str
    loaded: bool
    count: int
