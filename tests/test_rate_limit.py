"""P6.8 — Rate limit middleware stub."""

from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route
from starlette.testclient import TestClient

from app.api.middleware import RateLimitMiddleware
from app.config import settings


async def recommendations_ok(request: Request) -> JSONResponse:
    return JSONResponse({"ok": True})


def _build_app(limit: int) -> Starlette:
    app = Starlette(
        routes=[Route("/api/v1/recommendations", recommendations_ok, methods=["POST"])]
    )
    app.add_middleware(RateLimitMiddleware, limit_per_minute=limit)
    return app


def test_rate_limit_disabled_by_default():
    assert settings.rate_limit_per_minute == 0


def test_rate_limit_blocks_after_threshold():
    client = TestClient(_build_app(limit=2))
    payload = {"location": "x", "budget": "low", "cuisine": "y", "min_rating": 3}

    assert client.post("/api/v1/recommendations", json=payload).status_code == 200
    assert client.post("/api/v1/recommendations", json=payload).status_code == 200
    blocked = client.post("/api/v1/recommendations", json=payload)
    assert blocked.status_code == 429
    assert "Retry-After" in blocked.headers
