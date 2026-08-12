from fastapi import Request, HTTPException, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp
import time
import hashlib
from typing import Dict, Tuple

from app.core.config import settings
from app.core.redis_rate_limit import check_rate_limit


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Rate limiting middleware with plan-based limits.

    Limits per plan:
    - FREE: 100 requests/minute, 1000/hour
    - PRO: 500 requests/minute, 5000/hour
    - TEAM: 2000 requests/minute, 20000/hour
    """

    def __init__(self, app: ASGIApp, default_limits: Dict[str, Tuple[int, int]] = None):
        super().__init__(app)
        self.default_limits = default_limits or {
            "free": (100, 1000),  # (per_minute, per_hour)
            "pro": (500, 5000),
            "team": (2000, 20000),
        }

    async def dispatch(self, request: Request, call_next):
        client_id = self._get_client_id(request)
        user_plan = self._get_user_plan(request)

        limits = self.default_limits.get(user_plan, self.default_limits["free"])
        per_minute_limit, per_hour_limit = limits

        current_time = time.time()

        minute_limited, minute_retry_after, minute_remaining = check_rate_limit(
            identifier=client_id,
            max_requests=per_minute_limit,
            window_seconds=60,
            key_prefix="rate_limit:middleware:minute",
        )
        hour_limited = False
        hour_retry_after = None
        if not minute_limited:
            hour_limited, hour_retry_after, _ = check_rate_limit(
                identifier=client_id,
                max_requests=per_hour_limit,
                window_seconds=3600,
                key_prefix="rate_limit:middleware:hour",
            )

        if minute_limited or hour_limited:
            retry_after = minute_retry_after or hour_retry_after or 60
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "detail": "Rate limit exceeded. Please try again later.",
                    "retry_after_seconds": retry_after,
                },
                headers={
                    "X-RateLimit-Limit": str(per_minute_limit),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(int(current_time + retry_after)),
                    "Retry-After": str(retry_after),
                },
            )

        response = await call_next(request)

        response.headers["X-RateLimit-Limit"] = str(per_minute_limit)
        response.headers["X-RateLimit-Remaining"] = str(minute_remaining)
        response.headers["X-RateLimit-Reset"] = str(int(current_time + 60))

        return response

    def _get_real_client_ip(self, request: Request) -> str:
        """
        SECURITY: Get the real client IP, respecting TRUSTED_PROXIES.
        X-Forwarded-For is only trusted when the direct connection is from a
        known proxy. Otherwise, fall back to request.client.host.
        This prevents IP spoofing via X-Forwarded-For manipulation.
        """
        remote_addr = request.client.host if request.client else None
        if remote_addr and remote_addr in settings.TRUSTED_PROXIES:
            forwarded = request.headers.get("X-Forwarded-For", "")
            if forwarded:
                # Take the leftmost (original client) IP from the chain
                return forwarded.split(",")[0].strip()
        return remote_addr or "unknown"

    def _get_client_id(self, request: Request) -> str:
        client_ip = self._get_real_client_ip(request)

        auth_header = request.headers.get("Authorization", "")
        token = None
        if auth_header.startswith("Bearer "):
            token = auth_header[7:]
        else:
            token = request.cookies.get("access_token")

        if token:
            client_id = hashlib.sha256(
                f"{client_ip}:{token[:20]}".encode()
            ).hexdigest()[:16]
        else:
            client_id = hashlib.sha256(client_ip.encode()).hexdigest()[:16]

        return client_id

    def _get_user_plan(self, request: Request) -> str:
        try:
            if hasattr(request.state, "user"):
                user = request.state.user
                if hasattr(user, "plan"):
                    return (
                        user.plan.value
                        if hasattr(user.plan, "value")
                        else str(user.plan)
                    )
            auth_header = request.headers.get("Authorization", "")
            token = None
            if auth_header.startswith("Bearer "):
                token = auth_header[7:]
            else:
                token = request.cookies.get("access_token")

            if token:
                from app.services.auth import decode_token

                payload = decode_token(token)
                if payload:
                    return payload.get("plan", "free")
        except Exception:
            pass
        return "free"


class EndpointRateLimit:
    """
    Decorator/Dependency for endpoint-specific rate limiting.
    """

    def __init__(self, requests_per_minute: int, requests_per_hour: int = None):
        self.requests_per_minute = requests_per_minute
        self.requests_per_hour = requests_per_hour or requests_per_minute * 10

    async def __call__(self, request: Request):
        client_id = self._get_client_id(request)
        minute_limited, minute_retry_after, _ = check_rate_limit(
            identifier=client_id,
            max_requests=self.requests_per_minute,
            window_seconds=60,
            key_prefix="rate_limit:endpoint:minute",
        )
        if minute_limited:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded: {self.requests_per_minute} requests per minute",
                headers={"Retry-After": str(minute_retry_after or 60)},
            )

        hour_limited = False
        hour_retry_after = None
        if not minute_limited:
            hour_limited, hour_retry_after, _ = check_rate_limit(
                identifier=client_id,
                max_requests=self.requests_per_hour,
                window_seconds=3600,
                key_prefix="rate_limit:endpoint:hour",
            )
        if hour_limited:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded: {self.requests_per_hour} requests per hour",
                headers={"Retry-After": str(hour_retry_after or 3600)},
            )

    def _get_real_client_ip(self, request: Request) -> str:
        remote_addr = request.client.host if request.client else None
        if remote_addr and remote_addr in settings.TRUSTED_PROXIES:
            forwarded = request.headers.get("X-Forwarded-For", "")
            if forwarded:
                return forwarded.split(",")[0].strip()
        return remote_addr or "unknown"

    def _get_client_id(self, request: Request) -> str:
        client_ip = self._get_real_client_ip(request)
        auth_header = request.headers.get("Authorization", "")
        token = auth_header[7:] if auth_header.startswith("Bearer ") else request.cookies.get("access_token")
        if token:
            return hashlib.sha256(f"{client_ip}:{token[:20]}".encode()).hexdigest()[:16]
        return hashlib.sha256(client_ip.encode()).hexdigest()[:16]
SEARCH_RATE_LIMIT = EndpointRateLimit(requests_per_minute=20, requests_per_hour=200)
CHAT_RATE_LIMIT = EndpointRateLimit(requests_per_minute=10, requests_per_hour=100)
UPLOAD_RATE_LIMIT = EndpointRateLimit(requests_per_minute=5, requests_per_hour=50)
PASSWORD_RESET_RATE_LIMIT = EndpointRateLimit(requests_per_minute=3, requests_per_hour=10)
AUTH_RATE_LIMIT = EndpointRateLimit(requests_per_minute=5, requests_per_hour=20)
