"""
Cost tracking middleware for AI API usage.

Tracks costs for:
- Gemini Embedding API calls
- Gemini LLM API calls
- OpenAI API calls (fallback)
"""

from collections import defaultdict
from contextvars import ContextVar, Token
from datetime import datetime, timedelta
from typing import Dict, Optional
import logging

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp
import redis

from app.core.config import settings

logger = logging.getLogger(__name__)


# Pricing (as of 2024, update regularly)
PRICING = {
    "gemini_embedding": {
        "per_1k_tokens": 0.00001,  # $0.00001 per 1K tokens
    },
    "gemini_llm": {
        "input_per_1k": 0.00015,  # $0.00015 per 1K input tokens
        "output_per_1k": 0.0006,  # $0.0006 per 1K output tokens
    },
    "openai_embedding": {
        "per_1k_tokens": 0.00002,  # $0.00002 per 1K tokens
    },
    "openai_whisper": {
        "per_minute": 0.006,  # $0.006 per minute
    },
}

_SYSTEM_USER_ID = "system"
_current_cost_user: ContextVar[str] = ContextVar(
    "current_cost_user", default=_SYSTEM_USER_ID
)


def set_current_cost_user(user_id: Optional[str]) -> Token:
    return _current_cost_user.set(user_id or _SYSTEM_USER_ID)


def reset_current_cost_user(token: Token) -> None:
    _current_cost_user.reset(token)


def get_current_cost_user() -> str:
    return _current_cost_user.get()


def _get_redis_client() -> Optional[redis.Redis]:
    try:
        client = redis.from_url(
            settings.REDIS_URL,
            password=settings.REDIS_PASSWORD or None,
            decode_responses=True,
            socket_connect_timeout=5,
            socket_timeout=5,
        )
        client.ping()
        return client
    except Exception as exc:
        logger.warning("cost_tracking_redis_unavailable", extra={"error": str(exc)})
        return None


class CostTracker:
    """
    Tracks AI API costs per user and globally.
    """

    def __init__(self):
        self.redis = _get_redis_client()
        self.daily_costs: Dict[str, Dict[str, float]] = defaultdict(
            lambda: defaultdict(float)
        )
        self.user_costs: Dict[str, Dict[str, float]] = defaultdict(
            lambda: defaultdict(float)
        )
        self.last_reset = datetime.now()

    def _resolve_user_id(self, user_id: Optional[str]) -> str:
        if user_id and user_id != _SYSTEM_USER_ID:
            return user_id
        return get_current_cost_user()

    def _daily_key(self, date: str) -> str:
        return f"cost_tracking:daily:{date}"

    def _user_key(self, date: str, user_id: str) -> str:
        return f"cost_tracking:user:{date}:{user_id}"

    def _increment_cost(self, bucket: str, user_id: str, amount: float) -> None:
        today = datetime.now().strftime("%Y-%m-%d")

        if self.redis:
            try:
                daily_key = self._daily_key(today)
                user_key = self._user_key(today, user_id)
                pipe = self.redis.pipeline()
                pipe.hincrbyfloat(daily_key, bucket, amount)
                pipe.hincrbyfloat(user_key, bucket, amount)
                pipe.expire(daily_key, 7 * 24 * 3600)
                pipe.expire(user_key, 7 * 24 * 3600)
                pipe.execute()
                return
            except redis.RedisError as exc:
                logger.warning(
                    "cost_tracking_redis_write_failed", extra={"error": str(exc)}
                )

        self.daily_costs[today][bucket] += amount
        self.user_costs[user_id][bucket] += amount

    @staticmethod
    def _parse_cost_map(raw: Dict[str, str]) -> Dict[str, float]:
        return {key: float(value) for key, value in raw.items()}

    def track_embedding_cost(
        self,
        user_id: Optional[str],
        tokens: int,
        provider: str = "gemini",
    ) -> float:
        """Track embedding API cost."""
        resolved_user_id = self._resolve_user_id(user_id)
        cost_per_1k = PRICING.get(f"{provider}_embedding", {}).get("per_1k_tokens", 0)
        cost = (tokens / 1000) * cost_per_1k
        self._increment_cost("embedding", resolved_user_id, cost)

        # nosemgrep: python.lang.security.audit.logging.logger-credential-leak.python-logger-credential-disclosure - telemetry only: provider, user id, token counts, cost (no secrets)
        logger.info(
            "cost_tracking provider=%s type=embedding user=%s tokens=%s cost_usd=%.6f",
            provider,
            resolved_user_id,
            tokens,
            cost,
        )
        return cost

    def track_llm_cost(
        self,
        user_id: Optional[str],
        input_tokens: int,
        output_tokens: int,
        provider: str = "gemini",
    ) -> float:
        """Track LLM generation cost."""
        resolved_user_id = self._resolve_user_id(user_id)
        pricing = PRICING.get(f"{provider}_llm", {})
        input_cost = (input_tokens / 1000) * pricing.get("input_per_1k", 0)
        output_cost = (output_tokens / 1000) * pricing.get("output_per_1k", 0)
        total_cost = input_cost + output_cost

        self._increment_cost("llm", resolved_user_id, total_cost)

        # nosemgrep: python.lang.security.audit.logging.logger-credential-leak.python-logger-credential-disclosure - telemetry only: provider, user id, token counts, cost (no secrets)
        logger.info(
            "cost_tracking provider=%s type=llm user=%s input_tokens=%s output_tokens=%s cost_usd=%.6f",
            provider,
            resolved_user_id,
            input_tokens,
            output_tokens,
            total_cost,
        )
        return total_cost

    def get_daily_cost(self, date: Optional[str] = None) -> Dict[str, float]:
        """Get total cost for a specific day."""
        resolved_date = date or datetime.now().strftime("%Y-%m-%d")
        if self.redis:
            try:
                return self._parse_cost_map(
                    self.redis.hgetall(self._daily_key(resolved_date))
                )
            except redis.RedisError as exc:
                logger.warning(
                    "cost_tracking_redis_daily_read_failed", extra={"error": str(exc)}
                )
        return dict(self.daily_costs.get(resolved_date, {}))

    def get_user_cost(self, user_id: Optional[str]) -> Dict[str, float]:
        """Get total cost for a specific user for the current day."""
        resolved_user_id = self._resolve_user_id(user_id)
        today = datetime.now().strftime("%Y-%m-%d")
        if self.redis:
            try:
                return self._parse_cost_map(
                    self.redis.hgetall(self._user_key(today, resolved_user_id))
                )
            except redis.RedisError as exc:
                logger.warning(
                    "cost_tracking_redis_user_read_failed", extra={"error": str(exc)}
                )
        return dict(self.user_costs.get(resolved_user_id, {}))

    def get_total_daily_cost(self, date: Optional[str] = None) -> float:
        """Get total cost for a day across all services."""
        costs = self.get_daily_cost(date)
        return sum(costs.values())

    def check_daily_limit(self, limit_usd: float = 100.0) -> bool:
        """Check if daily spending limit is exceeded."""
        total = self.get_total_daily_cost()
        if total > limit_usd:
            logger.warning(
                "cost_alert daily_limit_exceeded total_usd=%.2f limit_usd=%.2f",
                total,
                limit_usd,
            )
            return False
        return True

    def check_user_limit(self, user_id: Optional[str], limit_usd: float = 10.0) -> bool:
        """Check if user spending limit is exceeded."""
        resolved_user_id = self._resolve_user_id(user_id)
        total = sum(self.get_user_cost(resolved_user_id).values())
        if total > limit_usd:
            logger.warning(
                "cost_alert user_limit_exceeded user=%s total_usd=%.2f limit_usd=%.2f",
                resolved_user_id,
                total,
                limit_usd,
            )
            return False
        return True

    def reset_daily_costs(self):
        """Reset in-memory daily costs (Redis keys expire automatically)."""
        cutoff = datetime.now() - timedelta(days=7)
        cutoff_str = cutoff.strftime("%Y-%m-%d")

        dates_to_remove = [
            date for date in self.daily_costs.keys() if date < cutoff_str
        ]
        for date in dates_to_remove:
            del self.daily_costs[date]

        self.last_reset = datetime.now()


def _get_request_user_id(request: Request) -> Optional[str]:
    token = None
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header[7:]
    else:
        token = request.cookies.get("access_token")

    if not token:
        return None

    try:
        from app.services.auth import decode_token

        payload = decode_token(token)
        if payload and payload.get("sub"):
            return str(payload["sub"])
    except Exception as exc:
        logger.warning("cost_tracking_user_resolution_failed", extra={"error": str(exc)})

    return None


# Global cost tracker instance
cost_tracker = CostTracker()


class CostTrackingMiddleware(BaseHTTPMiddleware):
    """
    Middleware to track and enforce cost limits.
    """

    def __init__(
        self,
        app: ASGIApp,
        daily_limit_usd: float = 100.0,
        user_limit_usd: float = 10.0,
    ):
        super().__init__(app)
        self.daily_limit_usd = daily_limit_usd
        self.user_limit_usd = user_limit_usd

    async def dispatch(self, request: Request, call_next):
        now = datetime.now()
        if (now - cost_tracker.last_reset).days >= 1:
            cost_tracker.reset_daily_costs()

        user_id = _get_request_user_id(request)
        context_token = set_current_cost_user(user_id)

        try:
            if not cost_tracker.check_daily_limit(self.daily_limit_usd):
                return JSONResponse(
                    status_code=429,
                    content={
                        "detail": "Daily API cost limit exceeded. Please try again tomorrow."
                    },
                )

            if user_id and not cost_tracker.check_user_limit(
                user_id, self.user_limit_usd
            ):
                return JSONResponse(
                    status_code=429,
                    content={
                        "detail": "Your daily AI usage limit has been reached. Please try again tomorrow."
                    },
                )

            return await call_next(request)
        finally:
            reset_current_cost_user(context_token)
