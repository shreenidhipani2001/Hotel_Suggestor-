import pytest
from fastapi.testclient import TestClient
from fastapi import status

from app.main import app
from app.api.routes import get_orchestrator, get_repository
from app.models.domain import (
    BudgetBand,
    Restaurant,
    UserBudget,
    UserPreferences,
    RecommendationResponse,
    Recommendation,
)
from app.data.repository import RestaurantRepository
from app.services.llm_client import LLMServerError
from app.services.orchestrator import RecommendationOrchestrator


@pytest.fixture
def api_client() -> TestClient:
    return TestClient(app)


@pytest.fixture
def mock_repo() -> RestaurantRepository:
    restaurants = [
        Restaurant(
            id="r1",
            name="Mock Bistro",
            city="Bangalore",
            area="Koramangala",
            cuisines=["Italian"],
            rating=4.5,
            budget_band=BudgetBand.MEDIUM,
        ),
        Restaurant(
            id="r2",
            name="Mock Curry",
            city="Delhi",
            area="CP",
            cuisines=["North Indian"],
            rating=4.0,
            budget_band=BudgetBand.LOW,
        ),
    ]
    return RestaurantRepository(restaurants)


class MockOrchestrator:
    def __init__(self, repo: RestaurantRepository) -> None:
        self.repo = repo

    def execute(
        self, preferences: UserPreferences, request_id: str | None = None
    ) -> RecommendationResponse:
        # Simply return a dummy response with the first restaurant in repo
        r = self.repo.get_all()[0]
        return RecommendationResponse(
            summary="Recommended one restaurant",
            recommendations=[
                Recommendation(
                    restaurant=r,
                    rank=1,
                    explanation="It matches your search perfectly.",
                )
            ],
            meta={"candidates_considered": 1, "filters_applied": ["location"]},
        )


def test_health_check_healthy(api_client, mock_repo):
    # Override get_repository dependency
    app.dependency_overrides[get_repository] = lambda: mock_repo
    
    try:
        response = api_client.get("/api/v1/health")
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["status"] == "healthy"
        assert data["loaded"] is True
        assert data["count"] == 2
    finally:
        app.dependency_overrides.clear()


def test_health_check_unhealthy(api_client):
    # Mock a repository with no restaurants loaded
    empty_repo = RestaurantRepository([])
    app.dependency_overrides[get_repository] = lambda: empty_repo
    
    try:
        response = api_client.get("/api/v1/health")
        assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
        data = response.json()
        assert data["status"] == "unhealthy"
        assert data["loaded"] is False
    finally:
        app.dependency_overrides.clear()


def test_metadata_endpoints(api_client, mock_repo):
    app.dependency_overrides[get_repository] = lambda: mock_repo
    
    try:
        response = api_client.get("/api/v1/metadata/locations")
        assert response.status_code == status.HTTP_200_OK
        locations = response.json()
        assert "Bangalore" in locations
        assert "Koramangala" in locations  # cities + areas (P4.6)

        response = api_client.get("/api/v1/metadata/cuisines")
        assert response.status_code == status.HTTP_200_OK
        assert "Italian" in response.json()
    finally:
        app.dependency_overrides.clear()


def test_metadata_503_when_store_empty(api_client):
    empty_repo = RestaurantRepository([])
    app.dependency_overrides[get_repository] = lambda: empty_repo

    try:
        assert api_client.get("/api/v1/metadata/locations").status_code == status.HTTP_503_SERVICE_UNAVAILABLE
        assert api_client.get("/api/v1/metadata/cuisines").status_code == status.HTTP_503_SERVICE_UNAVAILABLE
    finally:
        app.dependency_overrides.clear()


def test_recommendations_503_when_store_empty(api_client):
    empty_repo = RestaurantRepository([])
    app.dependency_overrides[get_repository] = lambda: empty_repo

    payload = {
        "location": "Bangalore",
        "budget": "medium",
        "cuisine": "Italian",
        "min_rating": 4.0,
    }

    try:
        response = api_client.post("/api/v1/recommendations", json=payload)
        assert response.status_code == status.HTTP_503_SERVICE_UNAVAILABLE
    finally:
        app.dependency_overrides.clear()


def test_recommendations_endpoint_success(api_client, mock_repo):
    # Set up overrides
    app.dependency_overrides[get_repository] = lambda: mock_repo
    app.dependency_overrides[get_orchestrator] = lambda: MockOrchestrator(mock_repo)
    
    payload = {
        "location": "Bangalore",
        "budget": "medium",
        "cuisine": "Italian",
        "min_rating": 4.0,
        "additional_preferences": "nice ambience",
        "top_k": 3
    }
    
    try:
        response = api_client.post("/api/v1/recommendations", json=payload)
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["summary"] == "Recommended one restaurant"
        assert len(data["recommendations"]) == 1
        assert data["recommendations"][0]["restaurant"]["name"] == "Mock Bistro"
        assert data["recommendations"][0]["explanation"] == "It matches your search perfectly."
    finally:
        app.dependency_overrides.clear()


def test_recommendations_endpoint_validation_error(api_client):
    # Submit payload missing required field "cuisine"
    payload = {
        "location": "Bangalore",
        "budget": "medium",
        "min_rating": 4.0,
    }
    response = api_client.post("/api/v1/recommendations", json=payload)
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY
    
    # Submit payload with rating out of bounds
    payload_invalid_rating = {
        "location": "Bangalore",
        "budget": "medium",
        "cuisine": "Italian",
        "min_rating": 6.5,
    }
    response = api_client.post("/api/v1/recommendations", json=payload_invalid_rating)
    assert response.status_code == status.HTTP_422_UNPROCESSABLE_ENTITY


class FailingOrchestrator:
    def execute(
        self, preferences: UserPreferences, request_id: str | None = None
    ) -> RecommendationResponse:
        raise LLMServerError("upstream down")


def test_recommendations_llm_upstream_502(api_client, mock_repo):
    app.dependency_overrides[get_repository] = lambda: mock_repo
    app.dependency_overrides[get_orchestrator] = lambda: FailingOrchestrator()

    payload = {
        "location": "Bangalore",
        "budget": "medium",
        "cuisine": "Italian",
        "min_rating": 4.0,
    }

    try:
        response = api_client.post("/api/v1/recommendations", json=payload)
        assert response.status_code == status.HTTP_502_BAD_GATEWAY
    finally:
        app.dependency_overrides.clear()
