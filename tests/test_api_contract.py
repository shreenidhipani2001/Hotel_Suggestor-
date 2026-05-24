"""
P6.4 — API contract tests: OpenAPI schemas align with frontend types (frontend/src/types/api.ts).
"""

import pytest
from fastapi.testclient import TestClient

from app.main import app

# Fields the React client sends/expects (keep in sync with frontend/src/types/api.ts)
USER_PREFERENCES_REQUEST_FIELDS = {
    "location",
    "budget",
    "cuisine",
    "min_rating",
    "additional_preferences",
    "top_k",
}

USER_PREFERENCES_REQUIRED = {"location", "budget", "cuisine"}

RECOMMENDATION_RESPONSE_TOP_LEVEL = {"summary", "recommendations", "meta"}

RESTAURANT_FIELDS = {
    "id",
    "name",
    "city",
    "area",
    "address",
    "cuisines",
    "rating",
    "estimated_cost",
    "budget_band",
}

RECOMMENDATION_ITEM_FIELDS = {"restaurant", "rank", "explanation"}

HEALTH_FIELDS = {"status", "loaded", "count"}


@pytest.fixture
def openapi_schema() -> dict:
    return app.openapi()


def test_openapi_user_preferences_schema(openapi_schema):
    props = openapi_schema["components"]["schemas"]["UserPreferences"]["properties"]
    assert USER_PREFERENCES_REQUEST_FIELDS <= set(props.keys())
    required = set(openapi_schema["components"]["schemas"]["UserPreferences"].get("required", []))
    assert USER_PREFERENCES_REQUIRED <= required
    # min_rating has a server default but is always accepted by the API
    assert "min_rating" in props


def test_openapi_recommendation_response_schema(openapi_schema):
    props = openapi_schema["components"]["schemas"]["RecommendationResponse"]["properties"]
    assert RECOMMENDATION_RESPONSE_TOP_LEVEL <= set(props.keys())


def test_openapi_restaurant_nested_schema(openapi_schema):
    props = openapi_schema["components"]["schemas"]["Restaurant"]["properties"]
    assert RESTAURANT_FIELDS <= set(props.keys())


def test_openapi_recommendation_item_schema(openapi_schema):
    props = openapi_schema["components"]["schemas"]["Recommendation"]["properties"]
    assert RECOMMENDATION_ITEM_FIELDS <= set(props.keys())


def test_openapi_health_schema(openapi_schema):
    props = openapi_schema["components"]["schemas"]["HealthResponse"]["properties"]
    assert HEALTH_FIELDS <= set(props.keys())


def test_openapi_metadata_routes_exist(openapi_schema):
    paths = openapi_schema["paths"]
    assert "/api/v1/metadata/locations" in paths
    assert "/api/v1/metadata/cuisines" in paths
    assert "get" in paths["/api/v1/metadata/locations"]
    assert "get" in paths["/api/v1/metadata/cuisines"]


def test_recommendations_returns_request_id_header():
    """Integration: X-Request-ID is echoed on responses (P6.5)."""
    client = TestClient(app)
    response = client.get("/api/v1/health")
    assert "x-request-id" in response.headers
    assert len(response.headers["x-request-id"]) >= 6
