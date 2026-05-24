import pytest
from pathlib import Path

from app.models.domain import BudgetBand, Restaurant, UserBudget, UserPreferences
from app.services.orchestrator import RecommendationOrchestrator
from app.services.recommendation_engine import RecommendationEngine
from app.data.repository import RestaurantRepository

FIXTURES = Path(__file__).parent / "fixtures"


class MockLLMClient:
    def __init__(self, response: str) -> None:
        self.response = response

    def complete(self, messages, *, temperature=None) -> str:
        return self.response


@pytest.fixture
def sample_prefs() -> UserPreferences:
    return UserPreferences(
        location="Bangalore",
        budget=UserBudget.MEDIUM,
        cuisine="Italian",
        min_rating=4.0,
        top_k=2,
    )


def test_orchestrator_success_path(repository, sample_prefs):
    raw = (FIXTURES / "llm_response_valid.json").read_text(encoding="utf-8")
    engine = RecommendationEngine(llm_client=MockLLMClient(raw))
    
    orchestrator = RecommendationOrchestrator(
        repository=repository,
        recommendation_engine=engine,
    )
    
    response = orchestrator.execute(sample_prefs)
    
    assert response.summary is not None
    assert len(response.recommendations) > 0
    # The sample repository in conftest.py has "Test Bistro" (Bangalore, Medium, Italian, rating 4.5)
    # So it should find 1 candidate ("Test Bistro").
    assert response.meta["candidates_considered"] == 1
    assert "location" in response.meta["filters_applied"]


def test_orchestrator_empty_candidates(repository, sample_prefs):
    # Change preferences to something that matches no candidates (e.g. city with no matching restaurants)
    empty_prefs = UserPreferences(
        location="NowhereCity",
        budget=UserBudget.MEDIUM,
        cuisine="Italian",
        min_rating=4.0,
    )
    
    # We pass a failing client, but it shouldn't even be called because filter is empty
    class FailingClient:
        def complete(self, messages, *, temperature=None):
            raise RuntimeError("Should not be called!")

    engine = RecommendationEngine(llm_client=FailingClient())
    orchestrator = RecommendationOrchestrator(
        repository=repository,
        recommendation_engine=engine,
    )
    
    response = orchestrator.execute(empty_prefs)
    
    assert response.recommendations == []
    assert response.summary is None
    assert response.meta["candidates_considered"] == 0
    assert "location" in response.meta["filters_applied"]
    assert response.meta["message"] is not None
