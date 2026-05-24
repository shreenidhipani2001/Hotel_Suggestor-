import pytest
from pydantic import ValidationError

from app.config import settings
from app.data.repository import RestaurantRepository
from app.models.domain import BudgetBand, Restaurant, UserBudget, UserPreferences
from app.services.filter_service import FilterService, preferences_to_criteria


@pytest.fixture
def filter_repository() -> RestaurantRepository:
    """Expanded fixture set for filter dimension tests."""
    restaurants = [
        Restaurant(
            id="r1",
            name="Test Bistro",
            city="Bangalore",
            area="Koramangala",
            cuisines=["Italian", "Continental"],
            rating=4.5,
            estimated_cost=800.0,
            budget_band=BudgetBand.MEDIUM,
            votes=100,
        ),
        Restaurant(
            id="r2",
            name="Budget Bites",
            city="Bangalore",
            area="Indiranagar",
            cuisines=["Chinese"],
            rating=3.8,
            estimated_cost=400.0,
            budget_band=BudgetBand.LOW,
            votes=50,
        ),
        Restaurant(
            id="r3",
            name="Fine Dine",
            city="Delhi",
            area="Connaught Place",
            cuisines=["North Indian"],
            rating=4.2,
            estimated_cost=2000.0,
            budget_band=BudgetBand.HIGH,
            votes=200,
        ),
        Restaurant(
            id="r4",
            name="Italian Corner",
            city="Bangalore",
            area="Koramangala",
            cuisines=["Italian"],
            rating=4.0,
            estimated_cost=900.0,
            budget_band=BudgetBand.MEDIUM,
            votes=80,
        ),
        Restaurant(
            id="r5",
            name="Unknown Cost Spot",
            city="Bangalore",
            area="HSR Layout",
            cuisines=["Cafe"],
            rating=4.1,
            estimated_cost=None,
            budget_band=BudgetBand.UNKNOWN,
            votes=30,
        ),
    ]
    return RestaurantRepository(restaurants)


@pytest.fixture
def filter_service() -> FilterService:
    return FilterService(max_candidates=30)


def _prefs(**kwargs) -> UserPreferences:
    defaults = {
        "location": "Bangalore",
        "budget": UserBudget.MEDIUM,
        "cuisine": "Italian",
        "min_rating": 3.5,
    }
    defaults.update(kwargs)
    return UserPreferences(**defaults)


def test_preferences_validation_rejects_empty_location():
    with pytest.raises(ValidationError):
        UserPreferences(location="  ", budget=UserBudget.LOW, cuisine="Chinese", min_rating=4.0)


def test_preferences_validation_rejects_empty_cuisine():
    with pytest.raises(ValidationError):
        UserPreferences(location="Bangalore", budget=UserBudget.LOW, cuisine="", min_rating=4.0)


def test_preferences_validation_rejects_invalid_rating():
    with pytest.raises(ValidationError):
        UserPreferences(location="Bangalore", budget=UserBudget.LOW, cuisine="Chinese", min_rating=6.0)


def test_preferences_clamps_top_k():
    prefs = UserPreferences(
        location="Bangalore",
        budget=UserBudget.LOW,
        cuisine="Chinese",
        min_rating=4.0,
        top_k=999,
    )
    assert prefs.top_k == settings.max_top_k


def test_preferences_to_criteria():
    prefs = _prefs(location="Koramangala", budget=UserBudget.LOW, cuisine="Chinese", min_rating=4.0)
    criteria = preferences_to_criteria(prefs)
    assert criteria.city == "Koramangala"
    assert criteria.budget_band == BudgetBand.LOW
    assert criteria.cuisine == "Chinese"
    assert criteria.min_rating == 4.0


def test_filter_by_location_city(filter_service, filter_repository):
    result = filter_service.filter(
        _prefs(location="Delhi", budget=UserBudget.HIGH, cuisine="North Indian"),
        filter_repository,
    )
    assert len(result.candidates) == 1
    assert result.candidates[0].name == "Fine Dine"


def test_filter_by_location_area(filter_service, filter_repository):
    result = filter_service.filter(
        _prefs(location="koramangala", cuisine="Italian", min_rating=3.5),
        filter_repository,
    )
    names = {c.name for c in result.candidates}
    assert names == {"Test Bistro", "Italian Corner"}


def test_filter_by_rating(filter_service, filter_repository):
    result = filter_service.filter(
        _prefs(location="Bangalore", cuisine="Chinese", min_rating=4.0),
        filter_repository,
    )
    assert all(c.rating >= 4.0 for c in result.candidates)
    assert "Budget Bites" not in {c.name for c in result.candidates}


def test_filter_by_budget(filter_service, filter_repository):
    result = filter_service.filter(
        _prefs(location="Bangalore", budget=UserBudget.LOW, cuisine="Chinese", min_rating=3.0),
        filter_repository,
    )
    assert len(result.candidates) == 1
    assert result.candidates[0].name == "Budget Bites"


def test_filter_excludes_unknown_budget_band(filter_service, filter_repository):
    result = filter_service.filter(
        _prefs(location="HSR Layout", budget=UserBudget.LOW, cuisine="Cafe", min_rating=3.0),
        filter_repository,
    )
    assert result.total_before_cap == 0
    assert result.candidates == []


def test_filter_by_cuisine_substring(filter_service, filter_repository):
    result = filter_service.filter(
        _prefs(location="Bangalore", cuisine="italian", min_rating=3.5),
        filter_repository,
    )
    assert len(result.candidates) >= 2
    assert all(any("italian" in c.lower() for c in r.cuisines) for r in result.candidates)


def test_filter_combined(filter_service, filter_repository):
    result = filter_service.filter(
        _prefs(location="Bangalore", budget=UserBudget.MEDIUM, cuisine="Italian", min_rating=4.0),
        filter_repository,
    )
    assert len(result.candidates) == 2
    assert result.candidates[0].name == "Test Bistro"
    assert result.candidates[0].rating >= result.candidates[1].rating


def test_filter_zero_matches(filter_service, filter_repository):
    result = filter_service.filter(
        _prefs(location="Bangalore", cuisine="Mexican", min_rating=4.5),
        filter_repository,
    )
    assert result.candidates == []
    assert result.total_before_cap == 0
    assert result.message is not None


def test_filter_respects_max_candidates(filter_repository):
    many = [
        Restaurant(
            id=f"r{i}",
            name=f"Place {i}",
            city="Bangalore",
            area="Indiranagar",
            cuisines=["Chinese"],
            rating=3.5 + (i % 10) * 0.1,
            budget_band=BudgetBand.LOW,
            votes=i,
        )
        for i in range(50)
    ]
    repo = RestaurantRepository(many)
    service = FilterService(max_candidates=10)
    result = service.filter(
        _prefs(location="Bangalore", budget=UserBudget.LOW, cuisine="Chinese", min_rating=3.0),
        repo,
    )
    assert result.total_before_cap == 50
    assert len(result.candidates) == 10


def test_additional_preferences_not_used_in_filter(filter_service, filter_repository):
    """FI-11: vegan in additional_preferences must not affect structural filter."""
    result_without = filter_service.filter(
        _prefs(location="Bangalore", cuisine="Italian", min_rating=3.5),
        filter_repository,
    )
    result_with = filter_service.filter(
        _prefs(
            location="Bangalore",
            cuisine="Italian",
            min_rating=3.5,
            additional_preferences="vegan only",
        ),
        filter_repository,
    )
    assert [c.id for c in result_without.candidates] == [c.id for c in result_with.candidates]


def test_applied_filters_populated(filter_service, filter_repository):
    result = filter_service.filter(_prefs(), filter_repository)
    assert result.applied_filters == {
        "location": "Bangalore",
        "budget": "medium",
        "cuisine": "Italian",
        "min_rating": 3.5,
    }
