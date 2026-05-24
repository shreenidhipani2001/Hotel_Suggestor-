"""LLM recommendation engine: prompt → call → parse → merge (with fallback)."""

import logging

from app.models.domain import RecommendationResponse, Restaurant, UserPreferences
from app.services.llm_client import LLMClient, LLMError, complete_with_retry, create_llm_client
from app.services.prompt_builder import PromptBuilder
from app.services.recommendation_merger import RecommendationMerger
from app.services.response_parser import ResponseParser

logger = logging.getLogger(__name__)


class RecommendationEngine:
    """Generates ranked recommendations with AI explanations."""

    def __init__(
        self,
        llm_client: LLMClient | None = None,
        prompt_builder: PromptBuilder | None = None,
        response_parser: ResponseParser | None = None,
        merger: RecommendationMerger | None = None,
    ) -> None:
        self._llm = llm_client
        self._prompt_builder = prompt_builder or PromptBuilder()
        self._parser = response_parser or ResponseParser()
        self._merger = merger or RecommendationMerger()

    @property
    def llm(self) -> LLMClient:
        if self._llm is None:
            self._llm = create_llm_client()
        return self._llm

    def recommend(
        self,
        preferences: UserPreferences,
        candidates: list[Restaurant],
    ) -> RecommendationResponse:
        if not candidates:
            return RecommendationResponse(
                summary=None,
                recommendations=[],
                meta={"candidates_considered": 0, "llm_fallback": False},
            )

        messages = self._prompt_builder.build_messages(preferences, candidates)
        allowed_ids = {c.id for c in candidates}
        logger.info(
            "LLM recommend: %s candidates, allowed_ids=%s",
            len(candidates),
            len(allowed_ids),
        )

        try:
            raw = complete_with_retry(self.llm, messages)
            parsed = self._parser.parse(raw)
            if parsed and parsed.recommendations:
                result = self._merger.merge(parsed, candidates, preferences)
                if result.recommendations:
                    result.meta["candidates_considered"] = len(candidates)
                    return result
            logger.warning("LLM parse yielded no valid recommendations; using fallback")
        except LLMError as exc:
            logger.warning("LLM call failed: %s", exc)
        except Exception as exc:
            logger.exception("Unexpected error during LLM recommendation: %s", exc)

        result = self._merger.fallback(candidates, preferences, reason="llm_failure")
        result.meta["candidates_considered"] = len(candidates)
        return result
