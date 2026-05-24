"""End-to-end golden path: filter → orchestrator → API (mocked LLM). P6.2."""

from pathlib import Path

import pytest
from fastapi import status
from fastapi.testclient import TestClient

from app.api.routes import get_orchestrator, get_repository
from app.data.repository import RestaurantRepository
from app.main import app
from app.models.domain import BudgetBand, Restaurant, UserBudget, UserPreferences
from app.services.orchestrator import RecommendationOrchestrator
from app.services.recommendation_engine import RecommendationEngine

FIXTURES = Path(__file__).parent / "fixtures"


class MockLLMClient:
    def __init__(self, response: str) -> None:
        self.response = response

    def complete(self, messages, *, temperature=None) -> str:
        return self.response


@pytest.fixture
def e2e_repository() -> RestaurantRepository:
    """Bangalore restaurants for golden-path filter."""
    return RestaurantRepository(
        [
            Restaurant(
                id="e2e1",
                name="Golden Italian",
                city="Bangalore",
                area="Koramangala",
                cuisines=["Italian", "Continental"],
                rating=4.6,
                estimated_cost=900.0,
                budget_band=BudgetBand.MEDIUM,
                votes=120,
            ),
            Restaurant(
                id="e2e2",
                name="Golden Italian Two",
                city="Bangalore",
                area="Indiranagar",
                cuisines=["Italian"],
                rating=4.3,
                estimated_cost=850.0,
                budget_band=BudgetBand.MEDIUM,
                votes=90,
            ),
            Restaurant(
                id="e2e3",
                name="Other Cuisine",
                city="Bangalore",
                cuisines=["Chinese"],
                rating=4.8,
                estimated_cost=600.0,
                budget_band=BudgetBand.LOW,
            ),
        ]
    )


def test_e2e_golden_path_bangalore_italian(e2e_repository):
    """SC-3/4/5: filter before LLM, explanations, full card fields."""
    raw = (FIXTURES / "llm_response_valid.json").read_text(encoding="utf-8")
    # Adapt fixture IDs to e2e restaurant ids
    raw = raw.replace('"r1"', '"e2e1"').replace('"r4"', '"e2e2"')

    engine = RecommendationEngine(llm_client=MockLLMClient(raw))
    orchestrator = RecommendationOrchestrator(
        repository=e2e_repository,
        recommendation_engine=engine,
    )

    prefs = UserPreferences(
        location="Bangalore",
        budget=UserBudget.MEDIUM,
        cuisine="Italian",
        min_rating=4.0,
        top_k=2,
    )

    response = orchestrator.execute(prefs)

    assert response.meta.get("llm_skipped") is False
    assert response.meta.get("total_matches_before_cap", 0) >= 1
    assert response.meta.get("candidates_considered", 0) >= 1
    assert len(response.recommendations) >= 1

    for rec in response.recommendations:
        assert rec.restaurant.name
        assert rec.restaurant.cuisines
        assert rec.restaurant.rating >= 4.0
        assert rec.explanation
        assert rec.rank >= 1

    assert response.summary is not None


def test_e2e_empty_filter_skips_llm(e2e_repository):
    engine = RecommendationEngine(llm_client=MockLLMClient("{}"))
    orchestrator = RecommendationOrchestrator(repository=e2e_repository, recommendation_engine=engine)

    prefs = UserPreferences(
        location="Nowhere",
        budget=UserBudget.HIGH,
        cuisine="Mexican",
        min_rating=4.9,
    )

    response = orchestrator.execute(prefs)

    assert response.recommendations == []
    assert response.meta.get("llm_skipped") is True
    assert response.meta.get("candidates_considered") == 0


@pytest.fixture
def api_client() -> TestClient:
    return TestClient(app)


def test_e2e_api_full_stack_mock_llm(api_client, e2e_repository):
    """P6.2: HTTP POST /recommendations through FastAPI with mocked LLM."""
    raw = (FIXTURES / "llm_response_valid.json").read_text(encoding="utf-8")
    raw = raw.replace('"r1"', '"e2e1"').replace('"r4"', '"e2e2"')

    engine = RecommendationEngine(llm_client=MockLLMClient(raw))
    orchestrator = RecommendationOrchestrator(
        repository=e2e_repository,
        recommendation_engine=engine,
    )

    app.dependency_overrides[get_repository] = lambda: e2e_repository
    app.dependency_overrides[get_orchestrator] = lambda: orchestrator

    payload = {
        "location": "Bangalore",
        "budget": "medium",
        "cuisine": "Italian",
        "min_rating": 4.0,
        "top_k": 2,
    }

    try:
        response = api_client.post("/api/v1/recommendations", json=payload)
        assert response.status_code == status.HTTP_200_OK
        assert "x-request-id" in response.headers

        data = response.json()
        assert data["meta"]["llm_skipped"] is False
        assert data["meta"]["total_matches_before_cap"] >= 1
        assert data["meta"].get("request_id")
        assert data["meta"].get("filter_duration_ms") is not None
        assert len(data["recommendations"]) >= 1

        for rec in data["recommendations"]:
            r = rec["restaurant"]
            assert r["name"]
            assert r["cuisines"]
            assert r["rating"] >= 4.0
            assert rec["explanation"]
            assert rec["rank"] >= 1
    finally:
        app.dependency_overrides.clear()


def test_e2e_api_empty_filter_returns_200(api_client, e2e_repository):
    """Empty filter: 200 with llm_skipped and no LLM call."""
    engine = RecommendationEngine(llm_client=MockLLMClient('{"recommendations":[]}'))
    orchestrator = RecommendationOrchestrator(
        repository=e2e_repository,
        recommendation_engine=engine,
    )

    app.dependency_overrides[get_repository] = lambda: e2e_repository
    app.dependency_overrides[get_orchestrator] = lambda: orchestrator

    try:
        response = api_client.post(
            "/api/v1/recommendations",
            json={
                "location": "Nowhere",
                "budget": "high",
                "cuisine": "Mexican",
                "min_rating": 4.9,
            },
        )
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["recommendations"] == []
        assert data["meta"]["llm_skipped"] is True
    finally:
        app.dependency_overrides.clear()
