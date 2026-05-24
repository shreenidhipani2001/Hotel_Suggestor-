"""HTTP middleware: request IDs and optional rate limiting (P6)."""

from __future__ import annotations

import logging
import time
import uuid
from collections import defaultdict
from typing import Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.config import settings

logger = logging.getLogger(__name__)

RECOMMENDATIONS_PATH = "/api/v1/recommendations"


class RequestIdMiddleware(BaseHTTPMiddleware):
    """Attach a short request ID to each request and response (P6.5)."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())[:8]
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Optional in-memory rate limit stub for POST /recommendations (P6.8).

    Disabled when RATE_LIMIT_PER_MINUTE is 0 (default).
    """

    def __init__(self, app, limit_per_minute: int = 0) -> None:
        super().__init__(app)
        self._limit = limit_per_minute
        self._hits: dict[str, list[float]] = defaultdict(list)

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        if (
            self._limit <= 0
            or request.method != "POST"
            or request.url.path != RECOMMENDATIONS_PATH
        ):
            return await call_next(request)

        client = request.client.host if request.client else "unknown"
        now = time.time()
        window_start = now - 60.0
        self._hits[client] = [t for t in self._hits[client] if t > window_start]

        if len(self._hits[client]) >= self._limit:
            request_id = getattr(request.state, "request_id", "—")
            logger.warning(
                "[%s] Rate limit exceeded for client %s (%s/min)",
                request_id,
                client,
                self._limit,
            )
            return JSONResponse(
                status_code=429,
                content={
                    "detail": "Too many recommendation requests. Try again in a minute.",
                },
                headers={"Retry-After": "60"},
            )

        self._hits[client].append(now)
        return await call_next(request)


def rate_limit_middleware_factory(app):
    return RateLimitMiddleware(app, limit_per_minute=settings.rate_limit_per_minute)
