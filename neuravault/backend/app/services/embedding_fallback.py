"""
Fallback embedding service using OpenAI embeddings.

Provides a backup when Gemini Embedding API is unavailable.
"""
from typing import List
from tenacity import retry, stop_after_attempt, wait_exponential
import openai
from app.core.config import settings


class OpenAIEmbeddingFallback:
    """
    Fallback embedding service using OpenAI text-embedding-3-small.

    Note: OpenAI embeddings are 1536-dimensional by default, but can be
    reduced to 768 dimensions to match Gemini Embedding 2.
    """

    def __init__(self):
        self.client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = "text-embedding-3-small"
        self.dimensions = 768  # Match Gemini dimensions

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=8),
    )
    def embed_chunks(self, chunks: List[str]) -> List[List[float]]:
        """
        Embed chunks using OpenAI API.

        Args:
            chunks: List of text strings to embed

        Returns:
            List of 768-dimensional embedding vectors
        """
        response = self.client.embeddings.create(
            model=self.model,
            input=chunks,
            dimensions=self.dimensions
        )
        return [item.embedding for item in response.data]

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=8),
    )
    def embed_query(self, query: str) -> List[float]:
        """
        Embed a single query using OpenAI API.

        Args:
            query: The search query string

        Returns:
            768-dimensional embedding vector
        """
        response = self.client.embeddings.create(
            model=self.model,
            input=[query],
            dimensions=self.dimensions
        )
        return response.data[0].embedding


# Singleton instance
openai_fallback = OpenAIEmbeddingFallback()
