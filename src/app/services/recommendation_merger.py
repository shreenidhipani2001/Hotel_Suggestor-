"""Merge parsed LLM output with restaurant records."""

import logging

from app.models.domain import (
    ParsedLLMResponse,
    Recommendation,
    RecommendationResponse,
    Restaurant,
    UserPreferences,
)

logger = logging.getLogger(__name__)

FALLBACK_EXPLANATION = (
    "Recommended based on rating ({rating}) and your preferences for {location}, "
    "{budget} budget, and {cuisine}. AI explanation unavailable."
)


class RecommendationMerger:
    def merge(
        self,
        parsed: ParsedLLMResponse,
        candidates: list[Restaurant],
        preferences: UserPreferences,
    ) -> RecommendationResponse:
        by_id = {c.id: c for c in candidates}
        allowed_ids = set(by_id.keys())
        recommendations: list[Recommendation] = []

        sorted_items = sorted(parsed.recommendations, key=lambda x: x.rank)
        for item in sorted_items:
            if item.restaurant_id not in allowed_ids:
                logger.warning("Dropping unknown restaurant_id from LLM: %s", item.restaurant_id)
                continue
            recommendations.append(
                Recommendation(
                    restaurant=by_id[item.restaurant_id],
                    rank=item.rank,
                    explanation=item.explanation,
                )
            )
            if len(recommendations) >= preferences.top_k:
                break

        # Re-number ranks sequentially
        for idx, rec in enumerate(recommendations, start=1):
            rec.rank = idx

        return RecommendationResponse(
            summary=parsed.summary,
            recommendations=recommendations,
            meta={"llm_fallback": False, "source": "llm"},
        )

    def fallback(
        self,
        candidates: list[Restaurant],
        preferences: UserPreferences,
        *,
        reason: str = "llm_failure",
    ) -> RecommendationResponse:
        """Rating-based ranking when LLM fails or returns invalid JSON."""
        sorted_candidates = sorted(
            candidates,
            key=lambda r: (r.rating, r.votes or 0, r.name.lower()),
            reverse=True,
        )[: preferences.top_k]

        recommendations = [
            Recommendation(
                restaurant=r,
                rank=idx,
                explanation=FALLBACK_EXPLANATION.format(
                    rating=r.rating,
                    location=preferences.location,
                    budget=preferences.budget.value,
                    cuisine=preferences.cuisine,
                ),
            )
            for idx, r in enumerate(sorted_candidates, start=1)
        ]

        return RecommendationResponse(
            summary=None,
            recommendations=recommendations,
            meta={"llm_fallback": True, "fallback_reason": reason},
        )
