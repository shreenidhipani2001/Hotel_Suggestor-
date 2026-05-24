import pytest

from app.ingestion.pipeline import validate_ingest_summary


def test_validate_ingest_summary_passes():
    validate_ingest_summary(
        {
            "input_rows": 51717,
            "output_rows": 9504,
            "distinct_areas": 100,
            "distinct_canonical_cities": 2,
        }
    )


def test_validate_ingest_summary_fails_low_input():
    with pytest.raises(RuntimeError, match="input_rows"):
        validate_ingest_summary({"input_rows": 100, "output_rows": 9504, "distinct_areas": 10})
