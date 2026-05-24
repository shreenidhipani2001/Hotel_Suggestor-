import json
from pathlib import Path

import pandas as pd
import pytest

from app.data.repository import RestaurantRepository, init_repository
from app.models.domain import BudgetBand, FilterCriteria


def test_get_all(repository: RestaurantRepository):
    assert len(repository.get_all()) == 3


def test_get_by_ids(repository: RestaurantRepository):
    found = repository.get_by_ids(["r1", "missing"])
    assert len(found) == 1
    assert found[0].id == "r1"


def test_filter_by_city(repository: RestaurantRepository):
    criteria = FilterCriteria(city="Bangalore")
    results = repository.filter(criteria)
    assert len(results) == 2
    assert all(r.city == "Bangalore" for r in results)


def test_filter_by_area_substring(repository: RestaurantRepository):
    criteria = FilterCriteria(city="koramangala")
    results = repository.filter(criteria)
    assert len(results) == 1
    assert results[0].name == "Test Bistro"


def test_filter_by_rating(repository: RestaurantRepository):
    criteria = FilterCriteria(min_rating=4.0)
    results = repository.filter(criteria)
    assert len(results) == 2
    assert all(r.rating >= 4.0 for r in results)


def test_filter_by_budget(repository: RestaurantRepository):
    criteria = FilterCriteria(budget_band=BudgetBand.LOW)
    results = repository.filter(criteria)
    assert len(results) == 1
    assert results[0].name == "Budget Bites"


def test_filter_by_cuisine(repository: RestaurantRepository):
    criteria = FilterCriteria(cuisine="italian")
    results = repository.filter(criteria)
    assert len(results) == 1
    assert results[0].name == "Test Bistro"


def test_distinct_cities(repository: RestaurantRepository):
    cities = repository.distinct_cities()
    assert "Bangalore" in cities
    assert "Delhi" in cities
    assert all(c in {"Bangalore", "Delhi", "Mumbai", "Chennai", "Hyderabad", "Kolkata", "Pune", "Gurgaon", "Noida"} for c in cities)


def test_distinct_areas(repository: RestaurantRepository):
    areas = repository.distinct_areas()
    assert len(areas) >= 2


def test_from_parquet_roundtrip(sample_restaurants, tmp_path: Path):
    from app.ingestion.pipeline import restaurants_to_dataframe

    path = tmp_path / "restaurants.parquet"
    df = restaurants_to_dataframe(sample_restaurants)
    df.to_parquet(path, index=False)

    repo = RestaurantRepository.from_parquet(path)
    assert repo.count() == 3
    r1 = repo.get_by_ids(["r1"])[0]
    assert r1.cuisines == ["Italian", "Continental"]
    assert r1.budget_band == BudgetBand.MEDIUM


def test_from_parquet_missing_file():
    with pytest.raises(FileNotFoundError):
        RestaurantRepository.from_parquet(Path("/nonexistent/file.parquet"))


def test_init_repository_empty_when_no_file(tmp_path):
    import app.data.repository as repo_module

    repo_module._repository = None
    repo = init_repository(path=tmp_path / "missing.parquet")
    assert repo.count() == 0
    assert not repo.loaded
