"""Regression tests for per-user AI cost attribution."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.services.embedding import EmbeddingService
from app.services.llm import LLMService

class TestEmbeddingCostTracking:
    def test_embed_query_uses_request_scoped_cost_user(self):
        service = EmbeddingService()

        with patch("app.services.embedding.embedding_cache.get", return_value=None), patch(
            "app.services.embedding.embedding_cache.set"
        ), patch(
            "app.services.embedding.gemini_embedding_breaker.call_sync",
            return_value=[0.1] * service.dimensions,
        ), patch(
            "app.services.embedding.cost_tracker.track_embedding_cost"
        ) as mock_track:
            result = service.embed_query("how many tokens")

        assert len(result) == service.dimensions
        mock_track.assert_called_once_with(None, 3, provider="gemini")

    def test_embed_chunks_uses_request_scoped_cost_user(self):
        service = EmbeddingService()
        chunks = ["first chunk", "second chunk here"]

        with patch(
            "app.services.embedding.embedding_cache.get_batch",
            return_value=[None, None],
        ), patch("app.services.embedding.embedding_cache.set_batch"), patch(
            "app.services.embedding.gemini_embedding_breaker.call_sync",
            return_value=[[0.1] * service.dimensions, [0.2] * service.dimensions],
        ), patch(
            "app.services.embedding.cost_tracker.track_embedding_cost"
        ) as mock_track:
            result = service.embed_chunks(chunks)

        assert len(result) == 2
        mock_track.assert_called_once_with(None, 5, provider="gemini")


@pytest.mark.asyncio
class TestLLMCostTracking:
    async def test_generate_uses_request_scoped_cost_user(self):
        service = LLMService()
        mock_response = SimpleNamespace(text="safe response", usage_metadata=None)
        mock_client = SimpleNamespace(
            models=SimpleNamespace(generate_content=MagicMock(return_value=mock_response))
        )
        mock_genai_types = SimpleNamespace(
            GenerateContentConfig=lambda **kwargs: kwargs
        )

        with patch("app.services.llm._USING_NEW_SDK", True), patch(
            "app.services.llm.genai",
            SimpleNamespace(Client=MagicMock(return_value=mock_client)),
        ), patch(
            "app.services.llm.genai_types",
            mock_genai_types,
            create=True,
        ), patch.object(
            service, "_guard_prompt_inputs", AsyncMock()
        ), patch.object(
            service,
            "_build_prompt",
            return_value={"system": "sys", "user": "user", "prompt_token_count": 4, "context_chunk_count": 1, "chunks": []},
        ), patch(
            "app.services.llm.validate_llm_output", side_effect=lambda text: text
        ), patch(
            "app.services.llm.cost_tracker.track_llm_cost"
        ) as mock_track:
            result = await service.generate("hello", [{"content": "context"}])

        assert result["ok"] is True
        mock_track.assert_called_once_with(
            None,
            input_tokens=result["usage"]["prompt_tokens"],
            output_tokens=result["usage"]["completion_tokens"],
        )

    async def test_generate_streaming_uses_request_scoped_cost_user(self):
        service = LLMService()
        stream_chunks = [SimpleNamespace(text="hello "), SimpleNamespace(text="world")]
        mock_client = SimpleNamespace(
            models=SimpleNamespace(
                generate_content_stream=MagicMock(return_value=stream_chunks)
            )
        )
        mock_genai_types = SimpleNamespace(
            GenerateContentConfig=lambda **kwargs: kwargs
        )

        with patch("app.services.llm._USING_NEW_SDK", True), patch(
            "app.services.llm.genai",
            SimpleNamespace(Client=MagicMock(return_value=mock_client)),
        ), patch(
            "app.services.llm.genai_types",
            mock_genai_types,
            create=True,
        ), patch.object(
            service, "_guard_prompt_inputs", AsyncMock()
        ), patch.object(
            service,
            "_build_prompt",
            return_value={"system": "sys", "user": "user", "prompt_token_count": 4, "context_chunk_count": 1, "chunks": []},
        ), patch(
            "app.services.llm.validate_llm_output", side_effect=lambda text: text
        ), patch(
            "app.services.llm.cost_tracker.track_llm_cost"
        ) as mock_track:
            events = [event async for event in service.generate_streaming("hello", [{"content": "context"}])]

        metadata_event = next(event for event in events if event["type"] == "metadata")
        assert metadata_event["usage"]["prompt_tokens"] >= 0
        mock_track.assert_called_once_with(
            None,
            input_tokens=metadata_event["usage"]["prompt_tokens"],
            output_tokens=metadata_event["usage"]["completion_tokens"],
        )
