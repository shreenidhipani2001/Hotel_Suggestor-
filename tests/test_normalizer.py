from app.ingestion.normalizer import (
    CANONICAL_CITIES,
    derive_budget_band,
    extract_city,
    make_restaurant_id,
    normalize_row,
    normalize_rows,
    parse_cost,
    parse_rating,
    split_cuisines,
)
from app.models.domain import BudgetBand


def test_parse_rating():
    assert parse_rating("4.1/5") == 4.1
    assert parse_rating("NEW") is None
    assert parse_rating(None) is None


def test_parse_cost():
    assert parse_cost("800") == 800.0
    assert parse_cost("1,200") == 1200.0
    assert parse_cost("-") is None


def test_derive_budget_band():
    assert derive_budget_band(400) == BudgetBand.LOW
    assert derive_budget_band(800) == BudgetBand.MEDIUM
    assert derive_budget_band(2000) == BudgetBand.HIGH
    assert derive_budget_band(None) == BudgetBand.UNKNOWN


def test_split_cuisines():
    assert split_cuisines("North Indian, Chinese") == ["North Indian", "Chinese"]


def test_extract_city_from_name():
    assert extract_city("942, Banashankari, Bangalore") == "Bangalore"
    assert extract_city("Some road, Bengaluru") == "Bangalore"


def test_extract_city_from_locality():
    assert extract_city("100 Feet Road, Koramangala 5th Block") == "Bangalore"
    assert extract_city("Shop 2, 560034") == "Bangalore"


def test_extract_city_rejects_garbage_tail():
    assert extract_city("Near Metro, Opposite Mall, St") is None


def test_extract_city_empty():
    assert extract_city("") is None


def test_all_normalized_cities_are_canonical(sample_raw_rows):
    restaurants, _ = normalize_rows(sample_raw_rows)
    for r in restaurants:
        assert r.city in CANONICAL_CITIES


def test_make_restaurant_id_stable():
    a = make_restaurant_id("Foo", "Bar St")
    b = make_restaurant_id("Foo", "Bar St")
    assert a == b


def test_normalize_row_valid(sample_raw_rows):
    row = sample_raw_rows[0]
    r = normalize_row(row)
    assert r is not None
    assert r.name == "Jalsa"
    assert r.city == "Bangalore"
    assert r.rating == 4.1
    assert r.estimated_cost == 800.0
    assert r.budget_band == BudgetBand.MEDIUM
    assert "North Indian" in r.cuisines


def test_normalize_row_skips_invalid(sample_raw_rows):
    assert normalize_row(sample_raw_rows[1]) is None
    assert normalize_row(sample_raw_rows[2]) is None


def test_normalize_rows_dedupes(sample_raw_rows):
    restaurants, stats = normalize_rows(sample_raw_rows)
    names = [r.name for r in restaurants]
    assert names.count("Duplicate Test") == 1
    dup = next(r for r in restaurants if r.name == "Duplicate Test")
    assert dup.rating == 4.5
    assert stats["deduped"] >= 1
