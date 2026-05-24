"""Recommendation orchestrator: filter → candidate check → LLM recommendation."""

import logging
import time
import uuid

from app.data.repository import RestaurantRepository, get_repository
from app.models.domain import RecommendationResponse, UserPreferences
from app.services.filter_service import FilterService
from app.services.recommendation_engine import RecommendationEngine

logger = logging.getLogger(__name__)


class RecommendationOrchestrator:
    """Orchestrates the end-to-end recommendation flow."""

    def __init__(
        self,
        repository: RestaurantRepository | None = None,
        filter_service: FilterService | None = None,
        recommendation_engine: RecommendationEngine | None = None,
    ) -> None:
        self._repository = repository
        self._filter_service = filter_service or FilterService()
        self._recommendation_engine = recommendation_engine or RecommendationEngine()

    @property
    def repository(self) -> RestaurantRepository:
        if self._repository is None:
            self._repository = get_repository()
        return self._repository

    def execute(
        self,
        preferences: UserPreferences,
        request_id: str | None = None,
    ) -> RecommendationResponse:
        """
        Execute the end-to-end recommendation flow.

        1. Apply deterministic filters on the dataset.
        2. If no candidates match, return immediately (skipping LLM).
        3. Call LLM engine to rank and explain remaining candidates.
        """
        request_id = request_id or str(uuid.uuid4())[:8]
        logger.info(
            "[%s] Orchestration start location=%s budget=%s cuisine=%s min_rating=%s top_k=%s",
            request_id,
            preferences.location,
            preferences.budget.value,
            preferences.cuisine,
            preferences.min_rating,
            preferences.top_k,
        )

        filter_start = time.perf_counter()
        filter_result = self._filter_service.filter(preferences, self.repository)
        filter_ms = (time.perf_counter() - filter_start) * 1000

        logger.info(
            "[%s] Filter complete in %.1fms: matched=%s capped_candidates=%s",
            request_id,
            filter_ms,
            filter_result.total_before_cap,
            len(filter_result.candidates),
        )

        if not filter_result.candidates:
            logger.info("[%s] No candidates — skipping LLM", request_id)
            return RecommendationResponse(
                summary=None,
                recommendations=[],
                meta={
                    "request_id": request_id,
                    "candidates_considered": 0,
                    "total_matches_before_cap": filter_result.total_before_cap,
                    "filter_duration_ms": round(filter_ms, 1),
                    "filters_applied": list(filter_result.applied_filters.keys()),
                    "message": filter_result.message,
                    "llm_skipped": True,
                },
            )

        llm_start = time.perf_counter()
        response = self._recommendation_engine.recommend(
            preferences, filter_result.candidates
        )
        llm_ms = (time.perf_counter() - llm_start) * 1000

        response.meta["request_id"] = request_id
        response.meta["filters_applied"] = list(filter_result.applied_filters.keys())
        response.meta["total_matches_before_cap"] = filter_result.total_before_cap
        response.meta["filter_duration_ms"] = round(filter_ms, 1)
        response.meta["llm_duration_ms"] = round(llm_ms, 1)
        response.meta["llm_skipped"] = False

        logger.info(
            "[%s] Orchestration complete in %.1fms (llm_fallback=%s, results=%s)",
            request_id,
            filter_ms + llm_ms,
            response.meta.get("llm_fallback", False),
            len(response.recommendations),
        )

        return response
