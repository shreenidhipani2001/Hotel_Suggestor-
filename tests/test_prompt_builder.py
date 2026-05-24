import json

from app.models.domain import BudgetBand, Restaurant, UserBudget, UserPreferences
from app.services.prompt_builder import PromptBuilder


def _sample_candidates() -> list[Restaurant]:
    return [
        Restaurant(
            id="abc123",
            name="Test Bistro",
            city="Bangalore",
            area="Koramangala",
            cuisines=["Italian"],
            rating=4.5,
            estimated_cost=800.0,
            budget_band=BudgetBand.MEDIUM,
        ),
        Restaurant(
            id="def456",
            name="Other Place",
            city="Bangalore",
            cuisines=["Chinese"],
            rating=4.0,
            estimated_cost=500.0,
            budget_band=BudgetBand.LOW,
        ),
    ]


def test_prompt_includes_all_candidate_ids():
    prefs = UserPreferences(
        location="Bangalore",
        budget=UserBudget.MEDIUM,
        cuisine="Italian",
        min_rating=4.0,
        top_k=2,
    )
    candidates = _sample_candidates()
    messages = PromptBuilder().build_messages(prefs, candidates)

    assert len(messages) == 2
    assert messages[0].role == "system"
    user_content = messages[1].content
    assert "abc123" in user_content
    assert "def456" in user_content
    assert "allowed_restaurant_ids" in user_content

    payload_start = user_content.index("{")
    payload = json.loads(user_content[payload_start : user_content.rindex("}") + 1])
    assert set(payload["allowed_restaurant_ids"]) == {"abc123", "def456"}
    assert payload["user_preferences"]["location"] == "Bangalore"
    assert payload["user_preferences"]["budget"] == "medium"


def test_prompt_includes_grounding_rules():
    messages = PromptBuilder().build_messages(
        UserPreferences(
            location="Bangalore",
            budget=UserBudget.LOW,
            cuisine="Chinese",
            min_rating=3.5,
        ),
        _sample_candidates(),
    )
    assert "ONLY" in messages[0].content or "only" in messages[0].content.lower()
    assert "restaurant_id" in messages[0].content
