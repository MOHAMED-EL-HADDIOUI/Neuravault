"""
Embedding cache service for caching embedding vectors.

Provides batch operations and task-type specific caching.
"""
import hashlib
from typing import List, Optional, Dict
from app.core.cache import cache_service
from app.core.logging import get_logger

logger = get_logger(__name__)


class EmbeddingCache:
    """
    Cache service specifically for embedding vectors.

    Features:
    - Batch get/set operations
    - Task-type specific caching (RETRIEVAL_DOCUMENT, RETRIEVAL_QUERY, etc.)
    - Automatic key generation from text content
    """

    def __init__(self):
        self.cache = cache_service

    def _make_key(self, text: str, task_type: str) -> str:
        """Generate cache key from text and task type."""
        text_hash = hashlib.sha256(text.encode()).hexdigest()[:16]
        return f"{task_type}:{text_hash}"

    def get(self, text: str, task_type: str = "default") -> Optional[List[float]]:
        """
        Get cached embedding for text.

        Args:
            text: Text to get embedding for
            task_type: Task type (e.g., "gemini:RETRIEVAL_QUERY")

        Returns:
            Cached embedding vector or None if not found
        """
        if not self.cache.enabled:
            return None

        try:
            key = self._make_key(text, task_type)
            return self.cache.get("embedding", key)
        except Exception as e:
            logger.error("embedding_cache_get_error", error=str(e))
            return None

    def set(self, text: str, embedding: List[float], task_type: str = "default") -> bool:
        """
        Cache embedding for text.

        Args:
            text: Text that was embedded
            embedding: Embedding vector
            task_type: Task type (e.g., "gemini:RETRIEVAL_QUERY")

        Returns:
            True if successful, False otherwise
        """
        if not self.cache.enabled:
            return False

        try:
            key = self._make_key(text, task_type)
            # Embeddings don't expire (ttl_seconds=None)
            return self.cache.set("embedding", key, embedding, ttl_seconds=None)
        except Exception as e:
            logger.error("embedding_cache_set_error", error=str(e))
            return False

    def get_batch(self, texts: List[str], task_type: str = "default") -> Dict[str, List[float]]:
        """
        Get cached embeddings for multiple texts.

        Args:
            texts: List of texts to get embeddings for
            task_type: Task type (e.g., "gemini:RETRIEVAL_DOCUMENT")

        Returns:
            Dictionary mapping text to embedding vector (only for cache hits)
        """
        if not self.cache.enabled:
            return {}

        cached = {}
        for text in texts:
            embedding = self.get(text, task_type)
            if embedding is not None:
                cached[text] = embedding

        if cached:
            logger.debug("embedding_cache_batch_hit", count=len(cached), total=len(texts))

        return cached

    def set_batch(
        self,
        texts: List[str],
        embeddings: List[List[float]],
        task_type: str = "default"
    ) -> int:
        """
        Cache embeddings for multiple texts.

        Args:
            texts: List of texts that were embedded
            embeddings: List of embedding vectors
            task_type: Task type (e.g., "gemini:RETRIEVAL_DOCUMENT")

        Returns:
            Number of embeddings successfully cached
        """
        if not self.cache.enabled:
            return 0

        if len(texts) != len(embeddings):
            logger.error("embedding_cache_batch_mismatch", texts=len(texts), embeddings=len(embeddings))
            return 0

        success_count = 0
        for text, embedding in zip(texts, embeddings):
            if self.set(text, embedding, task_type):
                success_count += 1

        logger.debug("embedding_cache_batch_set", count=success_count, total=len(texts))
        return success_count


# Global embedding cache instance
embedding_cache = EmbeddingCache()
