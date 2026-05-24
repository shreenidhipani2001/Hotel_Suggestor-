#!/usr/bin/env python
"""P4.11 — Smoke test: health + metadata + recommendations against running API."""

import json
import sys

import httpx

BASE = "http://localhost:8000/api/v1"


def main() -> int:
    try:
        with httpx.Client(timeout=60.0) as client:
            health = client.get(f"{BASE}/health")
            print("GET /health", health.status_code, health.json())

            if health.status_code != 200:
                print("Start API first: python scripts/run_api.py")
                return 1

            locs = client.get(f"{BASE}/metadata/locations")
            print("GET /metadata/locations", locs.status_code, f"count={len(locs.json())}")

            cuisines = client.get(f"{BASE}/metadata/cuisines")
            print("GET /metadata/cuisines", cuisines.status_code, f"count={len(cuisines.json())}")

            payload = {
                "location": "Bangalore",
                "budget": "medium",
                "cuisine": "Italian",
                "min_rating": 4.0,
                "top_k": 3,
            }
            rec = client.post(f"{BASE}/recommendations", json=payload)
            print("POST /recommendations", rec.status_code)
            if rec.status_code == 200:
                data = rec.json()
                print("  recommendations:", len(data.get("recommendations", [])))
                print("  summary:", (data.get("summary") or "")[:80])
            else:
                print(rec.text[:500])
                return 1

    except httpx.ConnectError:
        print("Cannot connect to API. Run: python scripts/run_api.py")
        return 1

    print("\nSmoke test OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
