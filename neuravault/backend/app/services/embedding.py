from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)
from typing import List, Union
from ..core.config import settings
import numpy as np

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


class EmbeddingService:
    """
    Service for generating embeddings using Gemini Embedding 2 (text-embedding-004).
    Supports batching, retry logic, and multiple task types.
    """

    def __init__(self):
        self.model = settings.EMBEDDING_MODEL
        self.dimensions = settings.EMBEDDING_DIMENSION

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        retry=retry_if_exception_type((ConnectionError, TimeoutError)),
    )
    def embed_chunks(
        self, chunks: List[str], task_type: str = "RETRIEVAL_DOCUMENT"
    ) -> List[List[float]]:
        """
        Embed a batch of text chunks using Gemini Embedding 2.

        Args:
            chunks: List of text strings to embed
            task_type: One of:
                - RETRIEVAL_DOCUMENT: for indexing documents
                - RETRIEVAL_QUERY: for search queries
                - SEMANTIC_SIMILARITY: for similarity comparison
                - CLASSIFICATION: for auto-tagging

        Returns:
            List of 768-dimensional embedding vectors
        """
        if _USING_NEW_SDK:
            client = _get_client()
            result = client.models.embed_content(
                model=self.model,
                contents=chunks,
                config=types.EmbedContentConfig(
                    task_type=task_type,
                    output_dimensionality=self.dimensions,
                ),
            )
            return [list(e.values) for e in result.embeddings]
        else:
            result = genai.embed_content(
                model=self.model,
                content=chunks,
                task_type=task_type,
                output_dimensionality=self.dimensions,
            )
            return result["embedding"]

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        retry=retry_if_exception_type((ConnectionError, TimeoutError)),
    )
    def embed_query(self, query: str) -> List[float]:
        """
        Embed a single search query.

        Args:
            query: The search query string

        Returns:
            768-dimensional embedding vector
        """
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
