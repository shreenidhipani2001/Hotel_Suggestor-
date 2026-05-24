#!/usr/bin/env python
"""P6 — Verify API is up, store loaded, and metadata endpoints respond."""

import sys

import httpx

BASE = "http://localhost:8000/api/v1"
CHECKS: list[tuple[str, bool]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    status = "OK" if ok else "FAIL"
    line = f"  [{status}] {name}"
    if detail:
        line += f" — {detail}"
    print(line)
    CHECKS.append((name, ok))


def main() -> int:
    print("Stack verification (API must be running)\n")

    try:
        with httpx.Client(timeout=30.0) as client:
            health = client.get(f"{BASE}/health")
            check("GET /health reachable", health.status_code in (200, 503))

            if health.status_code == 200:
                data = health.json()
                check("Store loaded", data.get("loaded") is True, f"count={data.get('count')}")
            else:
                check("Store loaded", False, "503 — run: python scripts/ingest.py")

            if health.status_code != 200:
                print("\nStart API: python scripts/run_api.py")
                return 1

            locs = client.get(f"{BASE}/metadata/locations")
            check("GET /metadata/locations", locs.status_code == 200, f"n={len(locs.json())}")

            cuisines = client.get(f"{BASE}/metadata/cuisines")
            check(
                "GET /metadata/cuisines",
                cuisines.status_code == 200,
                f"n={len(cuisines.json())}",
            )

            check(
                "X-Request-ID header",
                "x-request-id" in health.headers,
                health.headers.get("x-request-id", ""),
            )

    except httpx.ConnectError:
        print("  [FAIL] Cannot connect to http://localhost:8000")
        print("\nStart API: python scripts/run_api.py")
        return 1

    failed = sum(1 for _, ok in CHECKS if not ok)
    print()
    if failed:
        print(f"{failed} check(s) failed")
        return 1

    print("All checks passed. Start frontend: cd frontend && npm run dev")
    print("Manual E2E: docs/E2E_CHECKLIST.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
