import json
from pathlib import Path

import pytest

from app.models.domain import BudgetBand, Restaurant
from app.data.repository import RestaurantRepository

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def sample_raw_rows() -> list[dict]:
    path = FIXTURES / "sample_rows.json"
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture
def sample_restaurants() -> list[Restaurant]:
    return [
        Restaurant(
            id="r1",
            name="Test Bistro",
            city="Bangalore",
            area="Koramangala",
            address="123 Main St, Koramangala, Bangalore",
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
            address="45 Lane, Indiranagar, Bangalore",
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
            address="1 CP, New Delhi",
            cuisines=["North Indian"],
            rating=4.2,
            estimated_cost=2000.0,
            budget_band=BudgetBand.HIGH,
            votes=200,
        ),
    ]


@pytest.fixture
def repository(sample_restaurants: list[Restaurant]) -> RestaurantRepository:
    return RestaurantRepository(sample_restaurants)
