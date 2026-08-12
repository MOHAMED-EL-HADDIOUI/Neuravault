"""
Redis-based distributed rate limiting for multi-instance deployments.

This module provides a Redis-backed rate limiter that works correctly
across multiple backend instances, unlike in-memory solutions.
"""
from collections import defaultdict
from functools import wraps
import time
from typing import Optional
from fastapi import HTTPException, Request
import redis

from .config import settings
from .logging import get_logger

logger = get_logger(__name__)

# Initialize Redis client
try:
    redis_client = redis.from_url(
        settings.REDIS_URL,
        password=settings.REDIS_PASSWORD or None,
        decode_responses=True,
        socket_connect_timeout=5,
        socket_timeout=5,
    )
    # Test connection
    redis_client.ping()
    logger.info("redis_rate_limiter_initialized")
except Exception as e:
    logger.error("redis_rate_limiter_init_failed", error=str(e))
    redis_client = None


class RedisRateLimiter:
    """
    Redis-based rate limiter using sliding window algorithm.

    Features:
    - Distributed: Works across multiple backend instances
    - Sliding window: More accurate than fixed window
    - Automatic cleanup: Redis TTL handles expiration
    - Configurable: Per-endpoint limits
    """

    def __init__(
        self,
        redis_client: redis.Redis,
        key_prefix: str = "rate_limit",
    ):
        self.redis = redis_client
        self.key_prefix = key_prefix

    def check_rate_limit(
        self,
        identifier: str,
        max_requests: int,
        window_seconds: int,
    ) -> tuple[bool, Optional[int], int]:
        """
        Check if identifier is rate limited and increment the counter if allowed.

        Args:
            identifier: Unique identifier (IP address, user ID, etc.)
            max_requests: Maximum requests allowed in window
            window_seconds: Time window in seconds

        Returns:
            Tuple of (is_limited, retry_after_seconds, remaining_requests)
        """
        if not self.redis:
            # Fallback: allow request if Redis unavailable
            logger.warning("redis_unavailable_allowing_request")
            return False, None, max_requests - 1

        key = f"{self.key_prefix}:{identifier}"
        current_time = time.time()
        window_start = current_time - window_seconds

        try:
            pipe = self.redis.pipeline()
            pipe.zremrangebyscore(key, 0, window_start)
            pipe.zcard(key)
            current_state = pipe.execute()
            request_count = int(current_state[1])

            if request_count >= max_requests:
                # Get oldest timestamp in window to calculate retry_after
                oldest = self.redis.zrange(key, 0, 0, withscores=True)
                if oldest:
                    oldest_timestamp = oldest[0][1]
                    retry_after = int(oldest_timestamp + window_seconds - current_time)
                    return True, max(retry_after, 1), 0
                return True, window_seconds, 0

            member = f"{current_time}:{request_count + 1}"
            pipe = self.redis.pipeline()
            pipe.zadd(key, {member: current_time})
            pipe.expire(key, window_seconds)
            pipe.execute()

            remaining = max(max_requests - (request_count + 1), 0)
            return False, None, remaining

        except redis.RedisError as e:
            logger.error("redis_rate_limit_error", error=str(e))
            # Fallback: allow request if Redis fails
            return False, None, max_requests - 1

    def is_rate_limited(
        self,
        identifier: str,
        max_requests: int,
        window_seconds: int,
    ) -> tuple[bool, Optional[int]]:
        limited, retry_after, _ = self.check_rate_limit(
            identifier=identifier,
            max_requests=max_requests,
            window_seconds=window_seconds,
        )
        return limited, retry_after

    def reset(self, identifier: str) -> None:
        """Reset rate limit for identifier (useful for testing)."""
        if self.redis:
            key = f"{self.key_prefix}:{identifier}"
            try:
                self.redis.delete(key)
            except redis.RedisError as e:
                logger.error("redis_rate_limit_reset_error", error=str(e))


# Global rate limiter instance
rate_limiter = RedisRateLimiter(redis_client) if redis_client else None
_fallback_windows = defaultdict(list)
_prefix_limiters: dict[str, RedisRateLimiter] = {}


def _get_limiter(key_prefix: str) -> Optional[RedisRateLimiter]:
    if not redis_client:
        return None
    limiter = _prefix_limiters.get(key_prefix)
    if limiter is None:
        limiter = RedisRateLimiter(redis_client, key_prefix=key_prefix)
        _prefix_limiters[key_prefix] = limiter
    return limiter


def check_rate_limit(
    identifier: str,
    max_requests: int,
    window_seconds: int,
    key_prefix: str = "rate_limit",
) -> tuple[bool, Optional[int], int]:
    """
    Shared helper for distributed rate limiting with in-memory fallback.
    """
    limiter = _get_limiter(key_prefix)
    if limiter:
        return limiter.check_rate_limit(identifier, max_requests, window_seconds)

    key = f"{key_prefix}:{identifier}"
    current_time = time.time()
    requests = [ts for ts in _fallback_windows[key] if current_time - ts < window_seconds]
    _fallback_windows[key] = requests

    if len(requests) >= max_requests:
        retry_after = int(window_seconds - (current_time - requests[0])) if requests else window_seconds
        return True, max(retry_after, 1), 0

    requests.append(current_time)
    _fallback_windows[key] = requests
    remaining = max(max_requests - len(requests), 0)
    return False, None, remaining


def reset_rate_limit(
    identifier: str,
    *,
    key_prefix: str = "rate_limit",
) -> None:
    limiter = _get_limiter(key_prefix)
    if limiter:
        limiter.reset(identifier)
        return

    _fallback_windows.pop(f"{key_prefix}:{identifier}", None)


def rate_limit(
    max_requests: int = 5,
    window_seconds: int = 300,
    key_func: Optional[callable] = None,
):
    """
    Decorator for rate limiting endpoints using Redis.

    Args:
        max_requests: Maximum requests allowed in window
        window_seconds: Time window in seconds
        key_func: Optional function to extract identifier from request
                  Default: uses client IP address

    Example:
        @router.post("/login")
        @rate_limit(max_requests=5, window_seconds=300)
        async def login(request: Request, ...):
            ...
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Extract request from kwargs
            request = kwargs.get("request")
            if not request:
                # Try to find request in args
                for arg in args:
                    if isinstance(arg, Request):
                        request = arg
                        break

            if not request:
                logger.warning("rate_limit_no_request_found")
                return await func(*args, **kwargs)

            # Determine identifier
            if key_func:
                identifier = key_func(request)
            else:
                # Default: use client IP
                identifier = request.client.host if request.client else "unknown"

            # Check rate limit
            is_limited, retry_after, _ = check_rate_limit(
                identifier=identifier,
                max_requests=max_requests,
                window_seconds=window_seconds,
                key_prefix=f"rate_limit:{func.__module__}.{func.__name__}",
            )

            if is_limited:
                logger.warning(
                    "rate_limit_exceeded",
                    identifier=identifier,
                    max_requests=max_requests,
                    window_seconds=window_seconds,
                )
                raise HTTPException(
                    status_code=429,
                    detail=f"Too many requests. Please try again in {retry_after} seconds.",
                    headers={"Retry-After": str(retry_after)},
                )

            return await func(*args, **kwargs)

        return wrapper

    return decorator


def get_user_rate_limit_key(request: Request) -> str:
    """
    Get rate limit key based on authenticated user.
    Falls back to IP if not authenticated.
    """
    # Try to get user from request state (set by auth middleware)
    user = getattr(request.state, "user", None)
    if user:
        return f"user:{user.id}"

    # Fallback to IP
    return f"ip:{request.client.host if request.client else 'unknown'}"


def get_ip_rate_limit_key(request: Request) -> str:
    """Get rate limit key based on IP address only."""
    return f"ip:{request.client.host if request.client else 'unknown'}"
