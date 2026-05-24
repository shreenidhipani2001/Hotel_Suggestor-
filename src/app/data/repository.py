"""In-memory restaurant store backed by processed parquet."""

import json
import logging
from pathlib import Path

import pandas as pd

from app.config import settings
from app.models.domain import BudgetBand, FilterCriteria, Restaurant

logger = logging.getLogger(__name__)

_repository: "RestaurantRepository | None" = None

_LOAD_COLUMNS = [
    "id",
    "name",
    "city",
    "area",
    "address",
    "cuisines",
    "rating",
    "estimated_cost",
    "budget_band",
    "votes",
    "restaurant_type",
]


def _parse_cuisines(value: object) -> list[str]:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return []
    if isinstance(value, list):
        return [str(c) for c in value]
    if isinstance(value, str):
        return json.loads(value) if value else []
    return list(value)


def _records_to_restaurants(records: list[dict]) -> list[Restaurant]:
    restaurants: list[Restaurant] = []
    for row in records:
        estimated = row.get("estimated_cost")
        votes = row.get("votes")
        area = row.get("area")
        address = row.get("address")
        rest_type = row.get("restaurant_type")
        restaurants.append(
            Restaurant(
                id=str(row["id"]),
                name=str(row["name"]),
                city=str(row["city"]),
                area=str(area) if area is not None and pd.notna(area) and str(area).strip() else None,
                address=str(address)
                if address is not None and pd.notna(address) and str(address).strip()
                else None,
                cuisines=_parse_cuisines(row.get("cuisines")),
                rating=float(row["rating"]),
                estimated_cost=float(estimated) if estimated is not None and pd.notna(estimated) else None,
                budget_band=BudgetBand(str(row["budget_band"])),
                votes=int(votes) if votes is not None and pd.notna(votes) else None,
                restaurant_type=str(rest_type)
                if rest_type is not None and pd.notna(rest_type) and str(rest_type).strip()
                else None,
                metadata={},
            )
        )
    return restaurants


class RestaurantRepository:
    def __init__(self, restaurants: list[Restaurant]) -> None:
        self._restaurants = restaurants
        self._by_id = {r.id: r for r in restaurants}

    @property
    def loaded(self) -> bool:
        return len(self._restaurants) > 0

    def count(self) -> int:
        return len(self._restaurants)

    def get_all(self) -> list[Restaurant]:
        return self._restaurants

    def get_by_ids(self, ids: list[str]) -> list[Restaurant]:
        return [self._by_id[i] for i in ids if i in self._by_id]

    def distinct_cities(self) -> list[str]:
        from app.ingestion.normalizer import CANONICAL_CITIES

        return sorted({r.city for r in self._restaurants if r.city in CANONICAL_CITIES})

    def distinct_locations(self) -> list[str]:
        """Cities and areas for location dropdown (P4 metadata / P5 frontend)."""
        from app.ingestion.normalizer import CANONICAL_CITIES

        cities = {r.city for r in self._restaurants if r.city in CANONICAL_CITIES}
        areas = {r.area for r in self._restaurants if r.area}
        return sorted(cities | areas)

    def distinct_areas(self) -> list[str]:
        """Localities/areas for location filter tests (dataset is mostly Bangalore)."""
        areas = {r.area for r in self._restaurants if r.area}
        return sorted(areas)

    def distinct_cuisines(self) -> list[str]:
        cuisines: set[str] = set()
        for r in self._restaurants:
            cuisines.update(r.cuisines)
        return sorted(cuisines)

    def filter(self, criteria: FilterCriteria) -> list[Restaurant]:
        results = self._restaurants

        if criteria.city:
            city_lower = criteria.city.strip().lower()
            results = [
                r
                for r in results
                if r.city.lower() == city_lower
                or (r.area and city_lower in r.area.lower())
            ]

        if criteria.min_rating is not None:
            results = [r for r in results if r.rating >= criteria.min_rating]

        if criteria.budget_band is not None:
            results = [r for r in results if r.budget_band == criteria.budget_band]

        if criteria.cuisine:
            needle = criteria.cuisine.strip().lower()
            results = [
                r
                for r in results
                if any(needle in c.lower() for c in r.cuisines)
            ]

        return results

    @classmethod
    def from_parquet(cls, path: Path) -> "RestaurantRepository":
        if not path.exists():
            raise FileNotFoundError(f"Restaurant data not found: {path}")

        df = pd.read_parquet(path, columns=_LOAD_COLUMNS)
        restaurants = _records_to_restaurants(df.to_dict("records"))
        logger.info("Loaded %s restaurants from %s", len(restaurants), path)
        return cls(restaurants)


def load_repository(path: Path | None = None) -> RestaurantRepository:
    path = path or settings.data_path_resolved
    return RestaurantRepository.from_parquet(path)


def get_repository() -> RestaurantRepository:
    global _repository
    if _repository is None:
        path = settings.data_path_resolved
        if not path.exists():
            raise RuntimeError(
                f"Restaurant store not loaded. Run ingest first: python scripts/ingest.py "
                f"(expected file: {path})"
            )
        _repository = load_repository(path)
    return _repository


def init_repository(path: Path | None = None, force_reload: bool = False) -> RestaurantRepository:
    """Load repository at application startup."""
    global _repository
    if _repository is not None and not force_reload:
        return _repository
    path = path or settings.data_path_resolved
    if path.exists():
        _repository = load_repository(path)
    else:
        logger.warning(
            "Processed data missing at %s. Run: python scripts/ingest.py", path
        )
        _repository = RestaurantRepository([])
    return _repository
