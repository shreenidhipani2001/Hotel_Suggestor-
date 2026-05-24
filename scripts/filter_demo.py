#!/usr/bin/env python
"""Manual P2 verification: filter real data and print candidate summary."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from app.data.repository import init_repository
from app.models.domain import UserBudget, UserPreferences
from app.services.filter_service import FilterService


def main() -> None:
    repo = init_repository()
    if not repo.loaded:
        print("No data loaded. Run: python scripts/ingest.py")
        sys.exit(1)

    prefs = UserPreferences(
        location="Bangalore",
        budget=UserBudget.MEDIUM,
        cuisine="Italian",
        min_rating=4.0,
    )
    result = FilterService().filter(prefs, repo)

    print(f"Matches before cap: {result.total_before_cap}")
    print(f"Candidates returned: {len(result.candidates)}")
    print(f"Applied filters: {result.applied_filters}")
    if result.message:
        print(f"Message: {result.message}")
    print("\nTop 3:")
    for i, r in enumerate(result.candidates[:3], 1):
        print(
            f"  {i}. {r.name} | {', '.join(r.cuisines)} | "
            f"rating={r.rating} | {r.budget_band.value} | area={r.area}"
        )


if __name__ == "__main__":
    main()
