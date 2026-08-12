from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)
from typing import List, Union
from app.core.config import settings
from app.core.logging import get_logger
from app.core.circuit_breaker import gemini_embedding_breaker, openai_breaker, CircuitBreakerOpenError
from app.core.cost_tracking import cost_tracker
from app.services.embedding_cache import embedding_cache
import numpy as np

logger = get_logger(__name__)

try:
    from google import genai
    from google.genai import types

    _USING_NEW_SDK = True
except ImportError:
    try:
        import google.generativeai as genai

        _USING_NEW_SDK = False
    except ImportError:
        genai = None
        _USING_NEW_SDK = False

_client = None


def _get_client():
    global _client
    if _client is None and _USING_NEW_SDK:
        _client = genai.Client(api_key=settings.GOOGLE_API_KEY)
    return _client


def validate_embedding(embedding: List[float], expected_dim: int = 768) -> bool:
    """
    Validate embedding quality to catch API issues early.

    Args:
        embedding: Embedding vector to validate
        expected_dim: Expected dimensionality (default: 768)

    Returns:
        True if valid

    Raises:
        ValueError: If embedding is invalid
    """
    # Check type
    if not isinstance(embedding, (list, np.ndarray)):
        raise ValueError(f"Embedding must be list or array, got {type(embedding)}")

    # Check dimensionality
    if len(embedding) != expected_dim:
        raise ValueError(
            f"Embedding has {len(embedding)} dimensions, expected {expected_dim}"
        )

    # Convert to numpy for validation
    arr = np.array(embedding, dtype=float)

    # Check for NaN or Inf
    if np.any(np.isnan(arr)):
        raise ValueError("Embedding contains NaN values")

    if np.any(np.isinf(arr)):
        raise ValueError("Embedding contains Inf values")

    # Check if all zeros (indicates failure)
    if np.allclose(arr, 0):
        raise ValueError("Embedding is all zeros")

    # Check magnitude is reasonable (embeddings should be normalized or near-normalized)
    magnitude = np.linalg.norm(arr)
    if magnitude < 0.1 or magnitude > 100:
        logger.warning(
            "embedding_unusual_magnitude",
            magnitude=float(magnitude),
            expected_range="0.1-100"
        )

    return True


class EmbeddingService:
    """
    Service for generating embeddings using Gemini Embedding 2 (text-embedding-004).
    Supports batching, retry logic, multiple task types, and fallback to OpenAI.
    """

    def __init__(self):
        self.model = settings.EMBEDDING_MODEL
        self.dimensions = settings.EMBEDDING_DIMENSION
        self._fallback_enabled = bool(settings.OPENAI_API_KEY)
        self._fallback = None

    def _get_fallback(self):
        """Lazy load fallback service."""
        if self._fallback is None and self._fallback_enabled:
            try:
                from .embedding_fallback import openai_fallback
                self._fallback = openai_fallback
                logger.info("openai_fallback_initialized")
            except Exception as e:
                logger.warning("openai_fallback_init_failed", error=str(e))
                self._fallback_enabled = False
        return self._fallback

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        retry=retry_if_exception_type((ConnectionError, TimeoutError)),
    )
    def embed_chunks(
        self, chunks: List[str], task_type: str = "RETRIEVAL_DOCUMENT"
    ) -> List[List[float]]:
        """
        Embed a batch of text chunks using Gemini Embedding 2 with caching.
        Falls back to OpenAI if Gemini fails.

        Args:
            chunks: List of text strings to embed
            task_type: One of:
                - RETRIEVAL_DOCUMENT: for indexing documents
                - RETRIEVAL_QUERY: for search queries
                - SEMANTIC_SIMILARITY: for similarity comparison
                - CLASSIFICATION: for auto-tagging

        Returns:
            List of 768-dimensional embedding vectors

        Raises:
            ValueError: If embeddings are invalid
        """
        # Check cache for all chunks (provider-prefixed to avoid cross-contamination)
        cached_embeddings = embedding_cache.get_batch(chunks, task_type=f"gemini:{task_type}")

        # Identify chunks that need embedding
        chunks_to_embed = []
        chunks_to_embed_indices = []
        for i, (chunk, cached) in enumerate(zip(chunks, cached_embeddings)):
            if cached is None:
                chunks_to_embed.append(chunk)
                chunks_to_embed_indices.append(i)

        # If all chunks are cached, return immediately
        if not chunks_to_embed:
            logger.info("all_chunks_cached", total=len(chunks))
            return cached_embeddings

        logger.info("embedding_chunks_with_cache",
                   total=len(chunks),
                   cached=len(chunks) - len(chunks_to_embed),
                   to_embed=len(chunks_to_embed))

        def _do_embed():
            if _USING_NEW_SDK:
                client = _get_client()
                result = client.models.embed_content(
                    model=self.model,
                    contents=chunks_to_embed,
                    config=types.EmbedContentConfig(
                        task_type=task_type,
                        output_dimensionality=self.dimensions,
                    ),
                )
                return [list(e.values) for e in result.embeddings]
            else:
                result = genai.embed_content(
                    model=self.model,
                    content=chunks_to_embed,
                    task_type=task_type,
                    output_dimensionality=self.dimensions,
                )
                return result["embedding"]

        try:
            new_embeddings = gemini_embedding_breaker.call_sync(_do_embed)

            # Validate all new embeddings
            for i, embedding in enumerate(new_embeddings):
                try:
                    validate_embedding(embedding, self.dimensions)
                except ValueError as e:
                    logger.error(
                        "invalid_embedding_detected",
                        chunk_index=i,
                        error=str(e),
                        chunk_preview=chunks_to_embed[i][:100] if i < len(chunks_to_embed) else None
                    )
                    raise

            # Track cost
            total_tokens = sum(len(c.split()) for c in chunks_to_embed)
            cost_tracker.track_embedding_cost(None, total_tokens, provider="gemini")

            # Cache new embeddings (include provider in key)
            embedding_cache.set_batch(chunks_to_embed, new_embeddings, task_type=f"gemini:{task_type}")

            # Merge cached and new embeddings
            final_embeddings = cached_embeddings.copy()
            for idx, embedding in zip(chunks_to_embed_indices, new_embeddings):
                final_embeddings[idx] = embedding

            return final_embeddings

        except CircuitBreakerOpenError:
            logger.warning("gemini_embedding_circuit_open", chunk_count=len(chunks))
            if self._fallback_enabled:
                fallback = self._get_fallback()
                if fallback:
                    try:
                        logger.info("using_openai_fallback_circuit_open", chunk_count=len(chunks))
                        embeddings = fallback.embed_chunks(chunks)
                        for embedding in embeddings:
                            validate_embedding(embedding, self.dimensions)
                        total_tokens = sum(len(c.split()) for c in chunks)
                        cost_tracker.track_embedding_cost(
                            None, total_tokens, provider="openai"
                        )
                        return embeddings
                    except Exception as fallback_error:
                        logger.error("fallback_embedding_failed", error=str(fallback_error))
            raise

        except Exception as e:
            logger.error(
                "gemini_embedding_failed",
                error=str(e),
                chunk_count=len(chunks),
                attempting_fallback=self._fallback_enabled
            )

            if self._fallback_enabled:
                fallback = self._get_fallback()
                if fallback:
                    try:
                        logger.info("using_openai_fallback", chunk_count=len(chunks))
                        embeddings = fallback.embed_chunks(chunks)
                        for embedding in embeddings:
                            validate_embedding(embedding, self.dimensions)
                        total_tokens = sum(len(c.split()) for c in chunks)
                        cost_tracker.track_embedding_cost(
                            None, total_tokens, provider="openai"
                        )
                        return embeddings
                    except Exception as fallback_error:
                        logger.error("fallback_embedding_failed", error=str(fallback_error))

            raise

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        retry=retry_if_exception_type((ConnectionError, TimeoutError)),
    )
    def embed_query(self, query: str) -> List[float]:
        """
        Embed a single search query with caching.
        Falls back to OpenAI if Gemini fails.

        Args:
            query: The search query string

        Returns:
            768-dimensional embedding vector

        Raises:
            ValueError: If embedding is invalid
        """
        # Check cache first
        cached_embedding = embedding_cache.get(query, task_type="gemini:RETRIEVAL_QUERY")
        if cached_embedding is not None:
            logger.debug("using_cached_query_embedding", query_length=len(query))
            return cached_embedding

        try:
            def _do_query_embed():
                if _USING_NEW_SDK:
                    client = _get_client()
                    result = client.models.embed_content(
                        model=self.model,
                        contents=[query],
                        config=types.EmbedContentConfig(
                            task_type="RETRIEVAL_QUERY",
                            output_dimensionality=self.dimensions,
                        ),
                    )
                    return list(result.embeddings[0].values)
                else:
                    result = genai.embed_content(
                        model=self.model,
                        content=query,
                        task_type="RETRIEVAL_QUERY",
                        output_dimensionality=self.dimensions,
                    )
                    return result["embedding"]

            embedding = gemini_embedding_breaker.call_sync(_do_query_embed)

            validate_embedding(embedding, self.dimensions)

            cost_tracker.track_embedding_cost(
                None, len(query.split()), provider="gemini"
            )

            embedding_cache.set(query, embedding, task_type="gemini:RETRIEVAL_QUERY")

            return embedding

        except CircuitBreakerOpenError:
            logger.warning("gemini_query_embedding_circuit_open")
            if self._fallback_enabled:
                fallback = self._get_fallback()
                if fallback:
                    try:
                        embedding = fallback.embed_query(query)
                        validate_embedding(embedding, self.dimensions)
                        cost_tracker.track_embedding_cost(
                            None, len(query.split()), provider="openai"
                        )
                        embedding_cache.set(query, embedding, task_type="openai:RETRIEVAL_QUERY")
                        return embedding
                    except Exception as fallback_error:
                        logger.error("fallback_query_embedding_failed", error=str(fallback_error))
            raise

        except Exception as e:
            logger.error("gemini_query_embedding_failed", error=str(e), query_length=len(query))

            if self._fallback_enabled:
                fallback = self._get_fallback()
                if fallback:
                    try:
                        logger.info("using_openai_fallback_for_query")
                        embedding = fallback.embed_query(query)
                        validate_embedding(embedding, self.dimensions)
                        cost_tracker.track_embedding_cost(
                            None, len(query.split()), provider="openai"
                        )

                        embedding_cache.set(query, embedding, task_type="openai:RETRIEVAL_QUERY")

                        return embedding
                    except Exception as fallback_error:
                        logger.error("fallback_query_embedding_failed", error=str(fallback_error))

            raise

    def embed_tag_name(self, tag_name: str) -> List[float]:
        """Embed a tag name for semantic matching."""
        if _USING_NEW_SDK:
            client = _get_client()
            result = client.models.embed_content(
                model=self.model,
                contents=[tag_name],
                config=types.EmbedContentConfig(
                    task_type="CLASSIFICATION",
                    output_dimensionality=self.dimensions,
                ),
            )
            return list(result.embeddings[0].values)
        else:
            result = genai.embed_content(
                model=self.model,
                content=tag_name,
                task_type="CLASSIFICATION",
                output_dimensionality=self.dimensions,
            )
            return result["embedding"]

    def cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """Calculate cosine similarity between two vectors."""
        vec1_np = np.array(vec1)
        vec2_np = np.array(vec2)
        similarity = np.dot(vec1_np, vec2_np) / (
            np.linalg.norm(vec1_np) * np.linalg.norm(vec2_np)
        )
        return float(similarity)

    def batch_embed(
        self,
        texts: List[str],
        batch_size: int = 100,
        task_type: str = "RETRIEVAL_DOCUMENT",
    ) -> List[List[float]]:
        """
        Embed a large list of texts in batches.

        Args:
            texts: List of texts to embed
            batch_size: Number of texts per batch
            task_type: Task type for embedding

        Returns:
            List of embedding vectors
        """
        all_embeddings = []
        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]
            batch_embeddings = self.embed_chunks(batch, task_type)
            all_embeddings.extend(batch_embeddings)
        return all_embeddings


embedding_service = EmbeddingService()
