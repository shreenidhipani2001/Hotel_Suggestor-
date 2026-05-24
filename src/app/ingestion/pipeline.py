"""Offline ingest: load HF dataset -> normalize -> persist parquet."""

import json
import logging
from collections import Counter
from pathlib import Path

import pandas as pd

from app.config import settings
from app.ingestion.loader import discover_schema, load_dataset
from app.ingestion.normalizer import CANONICAL_CITIES, normalize_rows

logger = logging.getLogger(__name__)

MIN_INPUT_ROWS = 50_000
MIN_OUTPUT_ROWS = 9_000
MIN_DISTINCT_AREAS = 5


def restaurants_to_dataframe(restaurants: list) -> pd.DataFrame:
    records = []
    for r in restaurants:
        records.append(
            {
                "id": r.id,
                "name": r.name,
                "city": r.city,
                "area": r.area,
                "address": r.address,
                "cuisines": r.cuisines,
                "rating": r.rating,
                "estimated_cost": r.estimated_cost,
                "budget_band": r.budget_band.value,
                "votes": r.votes,
                "restaurant_type": r.restaurant_type,
                "metadata": json.dumps(r.metadata),
            }
        )
    return pd.DataFrame(records)


def validate_ingest_summary(summary: dict) -> None:
    """Raise if P1 acceptance thresholds are not met."""
    errors: list[str] = []

    if summary.get("input_rows", 0) < MIN_INPUT_ROWS:
        errors.append(f"input_rows {summary.get('input_rows')} < {MIN_INPUT_ROWS}")

    if summary.get("output_rows", 0) < MIN_OUTPUT_ROWS:
        errors.append(f"output_rows {summary.get('output_rows')} < {MIN_OUTPUT_ROWS}")

    if summary.get("distinct_areas", 0) < MIN_DISTINCT_AREAS:
        errors.append(
            f"distinct_areas {summary.get('distinct_areas')} < {MIN_DISTINCT_AREAS} "
            "(needed for location filter tests)"
        )

    canonical = summary.get("distinct_canonical_cities", 0)
    if canonical < 1:
        errors.append("no canonical cities in output")

    if errors:
        raise RuntimeError("Ingest validation failed: " + "; ".join(errors))


def run_ingest(
    output_path: Path | None = None,
    dataset_id: str | None = None,
    validate: bool = True,
) -> dict:
    """
    Full ingest pipeline. Writes parquet atomically.

    Returns summary dict with counts and distinct cities/areas.
    """
    output_path = output_path or settings.data_path_resolved
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = output_path.with_suffix(".parquet.tmp")

    logger.info("Discovering schema...")
    columns = discover_schema(dataset_id)
    logger.info("Dataset columns: %s", columns)

    logger.info("Loading dataset from Hugging Face (this may take several minutes)...")
    raw_rows = load_dataset(dataset_id=dataset_id, streaming=False)
    logger.info("Loaded %s raw rows", len(raw_rows))

    restaurants, norm_stats = normalize_rows(raw_rows)
    city_counts = Counter(r.city for r in restaurants)
    band_counts = Counter(r.budget_band.value for r in restaurants)
    area_count = len({r.area for r in restaurants if r.area})

    df = restaurants_to_dataframe(restaurants)
    df.to_parquet(temp_path, index=False)
    temp_path.replace(output_path)

    summary = {
        **norm_stats,
        "output_path": str(output_path),
        "distinct_canonical_cities": len(city_counts),
        "canonical_cities": sorted(city_counts.keys()),
        "top_cities": city_counts.most_common(10),
        "distinct_areas": area_count,
        "budget_bands": dict(band_counts),
        "note": (
            "Dataset is predominantly Bangalore; use areas/localities for "
            "in-city location filters when fewer than 5 canonical cities exist."
        ),
    }
    logger.info("Ingest complete: %s", summary)

    if validate:
        validate_ingest_summary(summary)

    return summary


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    summary = run_ingest()
    print(json.dumps(summary, indent=2, default=str))


if __name__ == "__main__":
    main()
