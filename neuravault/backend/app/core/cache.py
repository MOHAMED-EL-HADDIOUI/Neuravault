"""
Redis caching service for improved performance.

This module provides a centralized caching layer for frequently accessed data:
- User profiles (5 min TTL)
- Vault metadata (10 min TTL)
- Search results (1 min TTL)
- Embeddings (permanent, invalidate on update)
"""
import json
import hashlib
from typing import Optional, Any, Callable
from functools import wraps
import redis
from datetime import timedelta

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
    logger.info("redis_cache_initialized")
except Exception as e:
    logger.error("redis_cache_init_failed", error=str(e))
    redis_client = None


class CacheService:
    """
    Redis-based caching service with TTL support.

    Features:
    - Automatic serialization/deserialization
    - TTL support
    - Cache invalidation
    - Graceful degradation if Redis unavailable
    """

    def __init__(self, redis_client: Optional[redis.Redis] = None):
        self.redis = redis_client
        self.enabled = redis_client is not None

    def _make_key(self, prefix: str, identifier: str) -> str:
        """Generate cache key with prefix."""
        return f"cache:{prefix}:{identifier}"

    def get(self, prefix: str, identifier: str) -> Optional[Any]:
        """
        Get value from cache.

        Args:
            prefix: Cache key prefix (e.g., "user", "vault")
            identifier: Unique identifier (e.g., user_id, vault_id)

        Returns:
            Cached value or None if not found/expired
        """
        if not self.enabled:
            return None

        try:
            key = self._make_key(prefix, identifier)
            value = self.redis.get(key)
            if value:
                logger.debug("cache_hit", key=key)
                return json.loads(value)
            logger.debug("cache_miss", key=key)
            return None
        except Exception as e:
            logger.error("cache_get_error", error=str(e), prefix=prefix)
            return None

    def set(
        self,
        prefix: str,
        identifier: str,
        value: Any,
        ttl_seconds: Optional[int] = None
    ) -> bool:
        """
        Set value in cache with optional TTL.

        Args:
            prefix: Cache key prefix
            identifier: Unique identifier
            value: Value to cache (must be JSON serializable)
            ttl_seconds: Time to live in seconds (None = no expiration)

        Returns:
            True if successful, False otherwise
        """
        if not self.enabled:
            return False

        try:
            key = self._make_key(prefix, identifier)
            serialized = json.dumps(value)
            if ttl_seconds:
                self.redis.setex(key, ttl_seconds, serialized)
            else:
                self.redis.set(key, serialized)
            logger.debug("cache_set", key=key, ttl=ttl_seconds)
            return True
        except Exception as e:
            logger.error("cache_set_error", error=str(e), prefix=prefix)
            return False

    def delete(self, prefix: str, identifier: str) -> bool:
        """
        Delete value from cache.

        Args:
            prefix: Cache key prefix
            identifier: Unique identifier

        Returns:
            True if successful, False otherwise
        """
        if not self.enabled:
            return False

        try:
            key = self._make_key(prefix, identifier)
            self.redis.delete(key)
            logger.debug("cache_delete", key=key)
            return True
        except Exception as e:
            logger.error("cache_delete_error", error=str(e), prefix=prefix)
            return False

    def delete_pattern(self, pattern: str) -> int:
        """
        Delete all keys matching pattern.

        Args:
            pattern: Redis key pattern (e.g., "cache:user:*")

        Returns:
            Number of keys deleted
        """
        if not self.enabled:
            return 0

        try:
            keys = self.redis.keys(pattern)
            if keys:
                deleted = self.redis.delete(*keys)
                logger.info("cache_delete_pattern", pattern=pattern, count=deleted)
                return deleted
            return 0
        except Exception as e:
            logger.error("cache_delete_pattern_error", error=str(e), pattern=pattern)
            return 0

    def invalidate_user(self, user_id: str) -> None:
        """Invalidate all cache entries for a user."""
        self.delete("user_profile", user_id)
        self.delete("user_stats", user_id)
        logger.info("cache_invalidate_user", user_id=user_id)

    def invalidate_vault(self, vault_id: str) -> None:
        """Invalidate all cache entries for a vault."""
        self.delete("vault_metadata", vault_id)
        self.delete_pattern(f"cache:search:{vault_id}:*")
        logger.info("cache_invalidate_vault", vault_id=vault_id)

    def invalidate_document(self, document_id: str, vault_id: str) -> None:
        """Invalidate cache entries related to a document."""
        self.delete("document_metadata", document_id)
        self.delete_pattern(f"cache:embedding:{document_id}:*")
        self.invalidate_vault(vault_id)  # Invalidate vault search cache
        logger.info("cache_invalidate_document", document_id=document_id)


# Global cache service instance
cache_service = CacheService(redis_client)


def cached(
    prefix: str,
    ttl_seconds: int,
    key_func: Optional[Callable] = None
):
    """
    Decorator for caching function results.

    Args:
        prefix: Cache key prefix
        ttl_seconds: Time to live in seconds
        key_func: Optional function to generate cache key from args
                  Default: uses first argument as identifier

    Example:
        @cached(prefix="user_profile", ttl_seconds=300)
        async def get_user_profile(user_id: str):
            # Expensive database query
            return user_profile
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Generate cache key
            if key_func:
                identifier = key_func(*args, **kwargs)
            else:
                # Default: use first argument as identifier
                identifier = str(args[0]) if args else "default"

            # Try to get from cache
            cached_value = cache_service.get(prefix, identifier)
            if cached_value is not None:
                return cached_value

            # Cache miss - call function
            result = await func(*args, **kwargs)

            # Store in cache
            cache_service.set(prefix, identifier, result, ttl_seconds)

            return result

        return wrapper

    return decorator


def cache_search_results(vault_id: str, query: str, results: list) -> None:
    """
    Cache search results for a query.

    Args:
        vault_id: Vault ID
        query: Search query
        results: Search results to cache
    """
    # Generate cache key from query hash
    query_hash = hashlib.sha256(query.encode()).hexdigest()[:16]
    identifier = f"{vault_id}:{query_hash}"
    cache_service.set("search", identifier, results, ttl_seconds=60)


def get_cached_search_results(vault_id: str, query: str) -> Optional[list]:
    """
    Get cached search results for a query.

    Args:
        vault_id: Vault ID
        query: Search query

    Returns:
        Cached results or None if not found
    """
    query_hash = hashlib.sha256(query.encode()).hexdigest()[:16]
    identifier = f"{vault_id}:{query_hash}"
    return cache_service.get("search", identifier)


def cache_embedding(text: str, embedding: list) -> None:
    """
    Cache embedding for text.

    Args:
        text: Text that was embedded
        embedding: Embedding vector
    """
    # Generate cache key from text hash
    text_hash = hashlib.sha256(text.encode()).hexdigest()[:16]
    cache_service.set("embedding", text_hash, embedding, ttl_seconds=None)


def get_cached_embedding(text: str) -> Optional[list]:
    """
    Get cached embedding for text.

    Args:
        text: Text to get embedding for

    Returns:
        Cached embedding or None if not found
    """
    text_hash = hashlib.sha256(text.encode()).hexdigest()[:16]
    return cache_service.get("embedding", text_hash)
