from app.models.domain import (
    BudgetBand,
    ParsedLLMResponse,
    ParsedRecommendationItem,
    Restaurant,
    UserBudget,
    UserPreferences,
)
from app.services.recommendation_merger import RecommendationMerger


def _candidates() -> list[Restaurant]:
    return [
        Restaurant(
            id="r1",
            name="Test Bistro",
            city="Bangalore",
            cuisines=["Italian"],
            rating=4.5,
            budget_band=BudgetBand.MEDIUM,
        ),
        Restaurant(
            id="r2",
            name="Other",
            city="Bangalore",
            cuisines=["Chinese"],
            rating=3.8,
            budget_band=BudgetBand.LOW,
        ),
    ]


def _prefs() -> UserPreferences:
    return UserPreferences(
        location="Bangalore",
        budget=UserBudget.MEDIUM,
        cuisine="Italian",
        min_rating=4.0,
        top_k=2,
    )


def test_merge_builds_recommendations():
    parsed = ParsedLLMResponse(
        summary="Great picks",
        recommendations=[
            ParsedRecommendationItem(
                restaurant_id="r1",
                rank=1,
                explanation="Best Italian fit",
            ),
        ],
    )
    result = RecommendationMerger().merge(parsed, _candidates(), _prefs())
    assert len(result.recommendations) == 1
    assert result.recommendations[0].restaurant.name == "Test Bistro"
    assert result.recommendations[0].explanation == "Best Italian fit"
    assert result.meta["llm_fallback"] is False


def test_merge_drops_unknown_restaurant_id():
    parsed = ParsedLLMResponse(
        recommendations=[
            ParsedRecommendationItem(
                restaurant_id="unknown",
                rank=1,
                explanation="bad",
            ),
            ParsedRecommendationItem(
                restaurant_id="r1",
                rank=2,
                explanation="good",
            ),
        ]
    )
    result = RecommendationMerger().merge(parsed, _candidates(), _prefs())
    assert len(result.recommendations) == 1
    assert result.recommendations[0].restaurant.id == "r1"


def test_fallback_orders_by_rating():
    result = RecommendationMerger().fallback(_candidates(), _prefs())
    assert len(result.recommendations) == 2
    assert result.recommendations[0].restaurant.rating >= result.recommendations[1].restaurant.rating
    assert result.meta["llm_fallback"] is True
    assert "AI explanation unavailable" in result.recommendations[0].explanation
