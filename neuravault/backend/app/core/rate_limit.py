from fastapi import Request, HTTPException, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp
import time
import hashlib
from collections import defaultdict
from typing import Dict, Tuple
import asyncio

from app.core.config import settings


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
        self.request_counts: Dict[str, list] = defaultdict(list)
        self.cleanup_interval = 3600
        self._cleanup_task = None

    async def dispatch(self, request: Request, call_next):
        client_id = self._get_client_id(request)
        user_plan = self._get_user_plan(request)

        limits = self.default_limits.get(user_plan, self.default_limits["free"])
        per_minute_limit, per_hour_limit = limits

        current_time = time.time()

        if not self._check_rate_limit(
            client_id, current_time, per_minute_limit, per_hour_limit
        ):
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "detail": "Rate limit exceeded. Please try again later.",
                    "retry_after_seconds": 60,
                },
                headers={
                    "X-RateLimit-Limit": str(per_minute_limit),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(int(current_time + 60)),
                    "Retry-After": "60",
                },
            )

        response = await call_next(request)

        remaining = self._get_remaining(client_id, current_time, per_minute_limit)
        response.headers["X-RateLimit-Limit"] = str(per_minute_limit)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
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
     if auth_header.startswith("Bearer "):
         token = auth_header[7:]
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
            from app.models import User, PlanType

            auth_header = request.headers.get("Authorization", "")
            if auth_header.startswith("Bearer "):
                token = auth_header[7:]
                from app.services.auth import decode_token

                payload = decode_token(token)
                if payload:
                    return payload.get("plan", "free")
        except Exception:
            pass
        return "free"

    def _check_rate_limit(
        self,
        client_id: str,
        current_time: float,
        per_minute_limit: int,
        per_hour_limit: int,
    ) -> bool:
        cutoff_minute = current_time - 60
        cutoff_hour = current_time - 3600

        requests = self.request_counts[client_id]
        requests = [ts for ts in requests if ts > cutoff_hour]
        self.request_counts[client_id] = requests

        minute_count = sum(1 for ts in requests if ts > cutoff_minute)
        hour_count = len(requests)

        if minute_count >= per_minute_limit or hour_count >= per_hour_limit:
            return False

        requests.append(current_time)
        return True

    def _get_remaining(
        self, client_id: str, current_time: float, per_minute_limit: int
    ) -> int:
        cutoff_minute = current_time - 60
        requests = self.request_counts.get(client_id, [])
        recent = sum(1 for ts in requests if ts > cutoff_minute)
        return max(0, per_minute_limit - recent)


class EndpointRateLimit:
    """
    Decorator/Dependency for endpoint-specific rate limiting.
    """

    def __init__(self, requests_per_minute: int, requests_per_hour: int = None):
        self.requests_per_minute = requests_per_minute
        self.requests_per_hour = requests_per_hour or requests_per_minute * 10

    async def __call__(self, request: Request):
        client_id = self._get_client_id(request)
        current_time = time.time()
        cutoff_minute = current_time - 60
        cutoff_hour = current_time - 3600

        requests = endpoint_counts.get(client_id, [])
        requests = [ts for ts in requests if ts > cutoff_hour]

        minute_count = sum(1 for ts in requests if ts > cutoff_minute)
        hour_count = len(requests)

        if minute_count >= self.requests_per_minute:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded: {self.requests_per_minute} requests per minute",
                headers={"Retry-After": "60"},
            )

        if hour_count >= self.requests_per_hour:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded: {self.requests_per_hour} requests per hour",
                headers={"Retry-After": "3600"},
            )

        requests.append(current_time)
        endpoint_counts[client_id] = requests

 def _get_real_client_ip(self, request: Request) -> str:
         remote_addr = request.client.host if request.client else None
         if remote_addr and remote_addr in settings.TRUSTED_PROXIES:
             forwarded = request.headers.get("X-Forwarded-For", "")
             if forwarded:
                 return forwarded.split(",")[0].strip()
         return remote_addr or "unknown"

     def _get_client_id(self, request: Request) -> str:
         client_ip = self._get_real_client_ip(request)
         return hashlib.sha256(client_ip.encode()).hexdigest()[:16]

endpoint_counts: Dict[str, list] = defaultdict(list)


SEARCH_RATE_LIMIT = EndpointRateLimit(requests_per_minute=20, requests_per_hour=200)
CHAT_RATE_LIMIT = EndpointRateLimit(requests_per_minute=10, requests_per_hour=100)
UPLOAD_RATE_LIMIT = EndpointRateLimit(requests_per_minute=5, requests_per_hour=50)
