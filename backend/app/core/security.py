"""In-memory rate limiting, security headers middleware, and input helpers."""

import time
from collections import defaultdict, deque
from collections.abc import Callable
from threading import Lock

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Simple sliding-window per-client IP rate limiter for modular monolith."""

    def __init__(self, app, requests_per_minute: int = 120, trust_proxy_headers: bool = False):
        super().__init__(app)
        self.rpm = max(10, requests_per_minute)
        self.trust_proxy_headers = trust_proxy_headers
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def _client_key(self, request: Request) -> str:
        if self.trust_proxy_headers:
            fwd = request.headers.get("x-forwarded-for", "")
            if fwd:
                return fwd.split(",")[0].strip()
        return request.client.host if request.client else "unknown"

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Exempt health probes and SSE stream from strict per-minute capping
        path = request.url.path
        if path in {"/api/v1/health", "/api/v1/events", "/docs", "/openapi.json"}:
            return await call_next(request)

        now = time.monotonic()
        cutoff = now - 60.0
        key = self._client_key(request)

        with self._lock:
            dq = self._hits[key]
            while dq and dq[0] < cutoff:
                dq.popleft()
            if len(dq) >= self.rpm:
                return JSONResponse(
                    status_code=429,
                    content={
                        "error": "rate_limit_exceeded",
                        "message": f"Rate limit of {self.rpm} requests per minute exceeded.",
                    },
                    headers={"Retry-After": "60"},
                )
            dq.append(now)

        return await call_next(request)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Attach baseline defensive HTTP security headers."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "geolocation=(self), camera=(), microphone=()")
        return response
