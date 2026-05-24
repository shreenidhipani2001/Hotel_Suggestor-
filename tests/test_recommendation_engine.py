import json
from pathlib import Path

import pytest

from app.models.domain import BudgetBand, Restaurant, UserBudget, UserPreferences
from app.services.llm_client import LLMError, LLMRateLimitError
from app.services.recommendation_engine import RecommendationEngine

FIXTURES = Path(__file__).parent / "fixtures"


class MockLLMClient:
    def __init__(self, response: str) -> None:
        self.response = response
        self.calls = 0

    def complete(self, messages, *, temperature=None) -> str:
        self.calls += 1
        return self.response


class FailingLLMClient:
    def complete(self, messages, *, temperature=None) -> str:
        raise LLMError("boom")


class RetryThenSucceedClient:
    def __init__(self, response: str) -> None:
        self.response = response
        self.calls = 0

    def complete(self, messages, *, temperature=None) -> str:
        self.calls += 1
        if self.calls == 1:
            raise LLMRateLimitError("429")
        return self.response


def _candidates() -> list[Restaurant]:
    return [
        Restaurant(
            id="r1",
            name="Test Bistro",
            city="Bangalore",
            area="Koramangala",
            cuisines=["Italian"],
            rating=4.5,
            budget_band=BudgetBand.MEDIUM,
        ),
        Restaurant(
            id="r4",
            name="Italian Corner",
            city="Bangalore",
            cuisines=["Italian"],
            rating=4.0,
            budget_band=BudgetBand.MEDIUM,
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


def test_engine_with_valid_llm_response():
    raw = (FIXTURES / "llm_response_valid.json").read_text(encoding="utf-8")
    engine = RecommendationEngine(llm_client=MockLLMClient(raw))
    result = engine.recommend(_prefs(), _candidates())

    assert result.meta["llm_fallback"] is False
    assert len(result.recommendations) == 2
    assert result.recommendations[0].restaurant.id == "r1"
    assert result.summary is not None
    assert all(r.explanation for r in result.recommendations)


def test_engine_fallback_on_invalid_json():
    raw = (FIXTURES / "llm_response_invalid.json").read_text(encoding="utf-8")
    engine = RecommendationEngine(llm_client=MockLLMClient(raw))
    result = engine.recommend(_prefs(), _candidates())

    assert result.meta["llm_fallback"] is True
    assert len(result.recommendations) == 2
    assert result.recommendations[0].restaurant.rating >= result.recommendations[1].restaurant.rating


def test_engine_fallback_on_llm_error():
    engine = RecommendationEngine(llm_client=FailingLLMClient())
    result = engine.recommend(_prefs(), _candidates())
    assert result.meta["llm_fallback"] is True
    assert len(result.recommendations) == 2


def test_engine_empty_candidates():
    engine = RecommendationEngine(llm_client=FailingLLMClient())
    result = engine.recommend(_prefs(), [])
    assert result.recommendations == []


def test_complete_with_retry(monkeypatch):
    from app.services import llm_client as llm_module

    monkeypatch.setattr(llm_module.time, "sleep", lambda _: None)
    raw = (FIXTURES / "llm_response_valid.json").read_text(encoding="utf-8")
    client = RetryThenSucceedClient(raw)
    engine = RecommendationEngine(llm_client=client)
    result = engine.recommend(_prefs(), _candidates())
    assert client.calls == 2
    assert result.meta["llm_fallback"] is False
