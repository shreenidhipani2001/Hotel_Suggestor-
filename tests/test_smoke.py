from app.config import settings
from app.models.domain import BudgetBand, Restaurant


def test_settings_load():
    assert settings.hf_dataset_id
    assert settings.budget_low_max > 0


def test_restaurant_model():
    r = Restaurant(
        id="x",
        name="Test",
        city="Bangalore",
        cuisines=["Italian"],
        rating=4.0,
        budget_band=BudgetBand.MEDIUM,
    )
    assert r.location == "Bangalore"
