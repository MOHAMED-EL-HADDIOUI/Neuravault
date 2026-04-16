import logging
from time import perf_counter
from typing import Any, AsyncGenerator, Dict, List

try:
    from google import genai
    from google.genai import types as genai_types

    _USING_NEW_SDK = True
except ImportError:
    try:
        import google.generativeai as genai

        _USING_NEW_SDK = False
    except ImportError:
        genai = None
        _USING_NEW_SDK = False

from ..core.config import settings
from .chunking import count_tokens
from .prompts import build_rag_prompt

logger = logging.getLogger(__name__)


class LLMService:
    """
    LLM service for RAG chat using Gemini.
    Supports streaming responses and basic latency/token telemetry.
    """

    def __init__(self, model_name: str = "gemini-2.5-flash"):
        self.model_name = model_name
        self.max_context_chunks = 10
        self.max_context_tokens = 2000

    def _build_error(self, exc: Exception) -> Dict[str, Any]:
        return {
            "type": "generation_error",
            "message": "Failed to generate response",
            "detail": str(exc) if settings.DEBUG else None,
        }

    def _extract_usage(
        self,
        response: Any,
        prompt_token_count: int,
        output_text: str,
    ) -> Dict[str, int]:
        usage_metadata = getattr(response, "usage_metadata", None) if response else None
        prompt_tokens = getattr(usage_metadata, "prompt_token_count", None)
        completion_tokens = getattr(usage_metadata, "candidates_token_count", None)
        total_tokens = getattr(usage_metadata, "total_token_count", None)

        if prompt_tokens is None:
            prompt_tokens = prompt_token_count
        if completion_tokens is None:
            completion_tokens = count_tokens(output_text) if output_text else 0
        if total_tokens is None:
            total_tokens = prompt_tokens + completion_tokens

        return {
            "prompt_tokens": int(prompt_tokens),
            "completion_tokens": int(completion_tokens),
            "total_tokens": int(total_tokens),
        }

    def _log_telemetry(
        self,
        *,
        success: bool,
        latency_ms: int,
        usage: Dict[str, int],
        context_chunk_count: int,
        error_type: str | None = None,
    ) -> None:
        logger.info(
            "llm_call model=%s success=%s latency_ms=%s prompt_tokens=%s completion_tokens=%s total_tokens=%s context_chunks=%s error_type=%s",
            self.model_name,
            success,
            latency_ms,
            usage["prompt_tokens"],
            usage["completion_tokens"],
            usage["total_tokens"],
            context_chunk_count,
            error_type or "",
        )

    def _build_prompt(self, query: str, context_chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
        return build_rag_prompt(
            query=query,
            chunks=context_chunks,
            max_context_chunks=self.max_context_chunks,
            max_context_tokens=self.max_context_tokens,
        )

    async def generate_streaming(
        self, query: str, context_chunks: List[Dict[str, Any]]
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Generate a streaming response from Gemini.
        Yields structured content/error/metadata events.
        """
        prompt_data = self._build_prompt(query, context_chunks)
        full_response = ""
        started_at = perf_counter()

        try:
            if _USING_NEW_SDK:
                client = genai.Client(api_key=settings.GOOGLE_API_KEY)
                response = client.models.generate_content_stream(
                    model=self.model_name,
                    contents=prompt_data["user"],
                    config=genai_types.GenerateContentConfig(
                        system_instruction=prompt_data["system"],
                        max_output_tokens=2048,
                        temperature=0.7,
                        top_p=0.95,
                        top_k=40,
                    ),
                )
                for chunk in response:
                    if chunk.text:
                        full_response += chunk.text
                        yield {"type": "content", "content": chunk.text}
            else:
                model = genai.GenerativeModel(
                    self.model_name, system_instruction=prompt_data["system"]
                )
                generation_config = genai.types.GenerationConfig(
                    max_output_tokens=2048,
                    temperature=0.7,
                    top_p=0.95,
                    top_k=40,
                )
                response = model.generate_content(
                    prompt_data["user"], generation_config=generation_config, stream=True
                )
                for chunk in response:
                    if chunk.text:
                        full_response += chunk.text
                        yield {"type": "content", "content": chunk.text}

            latency_ms = int((perf_counter() - started_at) * 1000)
            usage = self._extract_usage(
                response=None,
                prompt_token_count=prompt_data["prompt_token_count"],
                output_text=full_response,
            )
            self._log_telemetry(
                success=True,
                latency_ms=latency_ms,
                usage=usage,
                context_chunk_count=prompt_data["context_chunk_count"],
            )
            yield {"type": "metadata", "usage": usage, "latency_ms": latency_ms}
        except Exception as exc:
            latency_ms = int((perf_counter() - started_at) * 1000)
            usage = self._extract_usage(
                response=None,
                prompt_token_count=prompt_data["prompt_token_count"],
                output_text=full_response,
            )
            error = self._build_error(exc)
            self._log_telemetry(
                success=False,
                latency_ms=latency_ms,
                usage=usage,
                context_chunk_count=prompt_data["context_chunk_count"],
                error_type=error["type"],
            )
            yield {
                "type": "error",
                "error": error,
                "usage": usage,
                "latency_ms": latency_ms,
            }

    async def generate(
        self, query: str, context_chunks: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Generate a non-streaming response from Gemini.
        Returns a structured result object.
        """
        prompt_data = self._build_prompt(query, context_chunks)
        started_at = perf_counter()

        try:
            if _USING_NEW_SDK:
                client = genai.Client(api_key=settings.GOOGLE_API_KEY)
                response = client.models.generate_content(
                    model=self.model_name,
                    contents=prompt_data["user"],
                    config=genai_types.GenerateContentConfig(
                        system_instruction=prompt_data["system"],
                        max_output_tokens=2048,
                        temperature=0.7,
                    ),
                )
                output_text = response.text or ""
            else:
                model = genai.GenerativeModel(
                    self.model_name, system_instruction=prompt_data["system"]
                )
                generation_config = genai.types.GenerationConfig(
                    max_output_tokens=2048,
                    temperature=0.7,
                )
                response = model.generate_content(
                    prompt_data["user"], generation_config=generation_config
                )
                output_text = response.text or ""

            latency_ms = int((perf_counter() - started_at) * 1000)
            usage = self._extract_usage(
                response=response,
                prompt_token_count=prompt_data["prompt_token_count"],
                output_text=output_text,
            )
            self._log_telemetry(
                success=True,
                latency_ms=latency_ms,
                usage=usage,
                context_chunk_count=prompt_data["context_chunk_count"],
            )
            return {
                "ok": True,
                "content": output_text,
                "error": None,
                "usage": usage,
                "latency_ms": latency_ms,
                "context_chunks": prompt_data["context_chunks"],
            }
        except Exception as exc:
            latency_ms = int((perf_counter() - started_at) * 1000)
            usage = self._extract_usage(
                response=None,
                prompt_token_count=prompt_data["prompt_token_count"],
                output_text="",
            )
            error = self._build_error(exc)
            self._log_telemetry(
                success=False,
                latency_ms=latency_ms,
                usage=usage,
                context_chunk_count=prompt_data["context_chunk_count"],
                error_type=error["type"],
            )
            return {
                "ok": False,
                "content": "",
                "error": error,
                "usage": usage,
                "latency_ms": latency_ms,
                "context_chunks": prompt_data["context_chunks"],
            }


llm_service = LLMService()
