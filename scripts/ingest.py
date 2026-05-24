#!/usr/bin/env python
"""CLI entry point for offline dataset ingest (P1)."""

import logging
import sys
from pathlib import Path

# Ensure src is on path when run as script
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from app.ingestion.pipeline import main

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    main()
