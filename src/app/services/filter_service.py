"""Deterministic restaurant filtering before LLM ranking."""

import logging
from typing import Any

from app.config import settings
from app.data.repository import RestaurantRepository
from app.models.domain import BudgetBand, FilterCriteria, FilterResult, Restaurant, UserPreferences

logger = logging.getLogger(__name__)


def preferences_to_criteria(preferences: UserPreferences) -> FilterCriteria:
    """Map validated user preferences to repository filter criteria."""
    return FilterCriteria(
        city=preferences.location,
        budget_band=BudgetBand(preferences.budget.value),
        cuisine=preferences.cuisine,
        min_rating=preferences.min_rating,
    )


def _sort_key(restaurant: Restaurant) -> tuple[float, int, str]:
    """Rating desc, then votes desc, then name asc for stable ties."""
    return (restaurant.rating, restaurant.votes or 0, restaurant.name.lower())


class FilterService:
    """Apply hard filters on structured data; cap candidates for LLM context."""

    def __init__(self, max_candidates: int | None = None) -> None:
        self.max_candidates = max_candidates or settings.max_candidates

    def filter(
        self,
        preferences: UserPreferences,
        repository: RestaurantRepository,
    ) -> FilterResult:
        """
        Filter restaurants matching user preferences.

        `additional_preferences` is not used here (reserved for LLM in P3).
        """
        criteria = preferences_to_criteria(preferences)
        applied_filters: dict[str, Any] = {
            "location": preferences.location,
            "budget": preferences.budget.value,
            "cuisine": preferences.cuisine,
            "min_rating": preferences.min_rating,
        }

        matches = repository.filter(criteria)
        # FI-09: unknown budget_band never matches user low/medium/high
        total_before_cap = len(matches)

        matches.sort(key=_sort_key, reverse=True)
        candidates = matches[: self.max_candidates]

        message = None
        if total_before_cap == 0:
            message = (
                f"No restaurants matched your filters in {preferences.location}. "
                "Try a lower minimum rating, a different cuisine, or another area."
            )
            logger.info(
                "Zero filter matches location=%s budget=%s cuisine=%s min_rating=%s",
                preferences.location,
                preferences.budget.value,
                preferences.cuisine,
                preferences.min_rating,
            )
        else:
            logger.info(
                "Filter matched %s restaurants (returning %s capped)",
                total_before_cap,
                len(candidates),
            )

        return FilterResult(
            candidates=candidates,
            total_before_cap=total_before_cap,
            applied_filters=applied_filters,
            message=message,
        )
