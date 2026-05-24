"""Parse and validate structured JSON from LLM responses."""

import json
import logging
import re

from pydantic import ValidationError

from app.models.domain import ParsedLLMResponse, ParsedRecommendationItem

logger = logging.getLogger(__name__)

_JSON_FENCE_PATTERN = re.compile(r"```(?:json)?\s*([\s\S]*?)\s*```", re.IGNORECASE)
_JSON_OBJECT_PATTERN = re.compile(r"\{[\s\S]*\}")


class ResponseParser:
    def extract_json_text(self, raw: str) -> str | None:
        text = raw.strip()
        if not text:
            return None

        fence_match = _JSON_FENCE_PATTERN.search(text)
        if fence_match:
            return fence_match.group(1).strip()

        if text.startswith("{") and text.endswith("}"):
            return text

        object_match = _JSON_OBJECT_PATTERN.search(text)
        if object_match:
            return object_match.group(0)

        return None

    def parse(self, raw: str) -> ParsedLLMResponse | None:
        json_text = self.extract_json_text(raw)
        if not json_text:
            logger.warning("No JSON found in LLM response")
            return None

        try:
            data = json.loads(json_text)
        except json.JSONDecodeError as exc:
            logger.warning("Invalid JSON in LLM response: %s", exc)
            return None

        try:
            items = data.get("recommendations", [])
            recommendations = [
                ParsedRecommendationItem(
                    restaurant_id=str(item["restaurant_id"]),
                    rank=int(item.get("rank", idx + 1)),
                    explanation=str(item.get("explanation", "Matches your search criteria.")),
                )
                for idx, item in enumerate(items)
                if isinstance(item, dict) and item.get("restaurant_id")
            ]
            return ParsedLLMResponse(
                summary=data.get("summary"),
                recommendations=recommendations,
            )
        except (KeyError, TypeError, ValueError, ValidationError) as exc:
            logger.warning("LLM response schema validation failed: %s", exc)
            return None
