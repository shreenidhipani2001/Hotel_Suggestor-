"""Load raw rows from the Hugging Face Zomato dataset."""

from collections.abc import Iterator
from typing import Any

from datasets import load_dataset as hf_load_dataset

from app.config import settings


def load_dataset(
    dataset_id: str | None = None,
    split: str = "train",
    streaming: bool = False,
) -> list[dict[str, Any]] | Iterator[dict[str, Any]]:
    """
    Load the dataset from Hugging Face.

    When streaming=False (default for ingest), returns a materialized list.
    When streaming=True, returns an iterator (for schema discovery).
    """
    dataset_id = dataset_id or settings.hf_dataset_id
    ds = hf_load_dataset(dataset_id, split=split, streaming=streaming)

    if streaming:
        return iter(ds)

    return list(ds)


# Backward-compatible alias
load_raw_dataset = load_dataset


def discover_schema(dataset_id: str | None = None) -> list[str]:
    """Return column names from the first row (schema discovery)."""
    row = next(load_dataset(dataset_id=dataset_id, streaming=True))
    return list(row.keys())
