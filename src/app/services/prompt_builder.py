"""Build grounded LLM prompts from user preferences and candidate restaurants."""

import json

from app.config import settings
from app.models.domain import LLMMessage, Restaurant, UserPreferences

SYSTEM_PROMPT = """You are a helpful restaurant recommendation advisor for Zomato-style dining in India.

RULES (strict):
1. Recommend ONLY from the restaurant_id values in the CANDIDATES list below.
2. Do NOT invent restaurants, IDs, ratings, or prices.
3. Rank the top N options that best match the user's preferences.
4. For each pick, explain why it fits location, budget, cuisine, rating, and any additional preferences.
5. Respond with valid JSON only — no markdown fences, no extra text.

OUTPUT JSON schema:
{
  "summary": "optional one-paragraph overview",
  "recommendations": [
    {
      "restaurant_id": "<id from candidates>",
      "rank": 1,
      "explanation": "why this restaurant fits"
    }
  ]
}"""


class PromptBuilder:
    def build_messages(
        self,
        preferences: UserPreferences,
        candidates: list[Restaurant],
    ) -> list[LLMMessage]:
        allowed_ids = [c.id for c in candidates]
        candidate_payload = [
            {
                "restaurant_id": c.id,
                "name": c.name,
                "city": c.city,
                "area": c.area,
                "cuisines": c.cuisines,
                "rating": c.rating,
                "estimated_cost": c.estimated_cost,
                "budget_band": c.budget_band.value,
            }
            for c in candidates
        ]

        additional = preferences.additional_preferences
        if additional and len(additional) > settings.max_additional_preferences_chars:
            additional = additional[: settings.max_additional_preferences_chars] + "..."

        user_payload = {
            "task": f"Rank the top {preferences.top_k} restaurants for this user.",
            "user_preferences": {
                "location": preferences.location,
                "budget": preferences.budget.value,
                "cuisine": preferences.cuisine,
                "min_rating": preferences.min_rating,
                "additional_preferences": additional,
            },
            "allowed_restaurant_ids": allowed_ids,
            "candidates": candidate_payload,
        }

        user_content = (
            "USER REQUEST (JSON):\n"
            f"{json.dumps(user_payload, indent=2)}\n\n"
            f"Return exactly up to {preferences.top_k} recommendations using only allowed_restaurant_ids."
        )

        return [
            LLMMessage(role="system", content=SYSTEM_PROMPT),
            LLMMessage(role="user", content=user_content),
        ]
