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

from app.core.config import settings
from .chunking import count_tokens
from .prompts import build_rag_prompt
from app.core.security import validate_llm_output
from app.core.circuit_breaker import gemini_llm_breaker, CircuitBreakerOpenError
from app.core.cost_tracking import cost_tracker
from app.services.content_moderation import ContentModerationService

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
        # nosemgrep: python.lang.security.audit.logging.logger-credential-leak.python-logger-credential-disclosure - telemetry only: model name, latency, token counts (no secrets)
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

    async def _guard_prompt_inputs(
        self, query: str, context_chunks: List[Dict[str, Any]]
    ) -> None:
        moderation_sample = "\n".join(
            [query, *[(chunk.get("content") or "")[:300] for chunk in context_chunks[:3]]]
        ).strip()

        if not moderation_sample:
            return

        is_safe, reason, _ = await ContentModerationService.moderate_content(
            moderation_sample[:4000]
        )
        if not is_safe:
            raise ValueError(reason or "Prompt content failed moderation")

    def _build_prompt(
        self,
        query: str,
        context_chunks: List[Dict[str, Any]],
        conversation_history: List[Dict[str, str]] | None = None,
    ) -> Dict[str, Any]:
        return build_rag_prompt(
            query=query,
            chunks=context_chunks,
            max_context_chunks=self.max_context_chunks,
            max_context_tokens=self.max_context_tokens,
            conversation_history=conversation_history,
        )

    async def generate_streaming(
        self,
        query: str,
        context_chunks: List[Dict[str, Any]],
        conversation_history: List[Dict[str, str]] | None = None,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Generate a streaming response from Gemini.
        Yields structured content/error/metadata events.
        """
        prompt_data = {
            "prompt_token_count": 0,
            "context_chunk_count": 0,
            "chunks": [],
        }
        full_response = ""
        started_at = perf_counter()

        try:
            await self._guard_prompt_inputs(query, context_chunks)
            prompt_data = self._build_prompt(
                query, context_chunks, conversation_history=conversation_history
            )
            if gemini_llm_breaker.state.value == "open":
                raise CircuitBreakerOpenError(f"Circuit breaker 'gemini_llm' is OPEN")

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
                        safe_text = validate_llm_output(chunk.text)
                        full_response += safe_text
                        yield {"type": "content", "content": safe_text}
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
                        safe_text = validate_llm_output(chunk.text)
                        full_response += safe_text
                        yield {"type": "content", "content": safe_text}

            gemini_llm_breaker._record_success()

            latency_ms = int((perf_counter() - started_at) * 1000)
            usage = self._extract_usage(
                response=None,
                prompt_token_count=prompt_data["prompt_token_count"],
                output_text=full_response,
            )

            cost_tracker.track_llm_cost(
                None,
                input_tokens=usage["prompt_tokens"],
                output_tokens=usage["completion_tokens"],
            )

            self._log_telemetry(
                success=True,
                latency_ms=latency_ms,
                usage=usage,
                context_chunk_count=prompt_data["context_chunk_count"],
            )
            yield {"type": "metadata", "usage": usage, "latency_ms": latency_ms}
        except Exception as exc:
            gemini_llm_breaker._record_failure()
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
        self,
        query: str,
        context_chunks: List[Dict[str, Any]],
        conversation_history: List[Dict[str, str]] | None = None,
    ) -> Dict[str, Any]:
        """
        Generate a non-streaming response from Gemini.
        Returns a structured result object.
        """
        prompt_data = {
            "prompt_token_count": 0,
            "context_chunk_count": 0,
            "chunks": [],
        }
        started_at = perf_counter()

        try:
            await self._guard_prompt_inputs(query, context_chunks)
            prompt_data = self._build_prompt(
                query, context_chunks, conversation_history=conversation_history
            )
            if gemini_llm_breaker.state.value == "open":
                raise CircuitBreakerOpenError(f"Circuit breaker 'gemini_llm' is OPEN")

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
                output_text = validate_llm_output(response.text or "")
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
                output_text = validate_llm_output(response.text or "")

            gemini_llm_breaker._record_success()

            latency_ms = int((perf_counter() - started_at) * 1000)
            usage = self._extract_usage(
                response=response,
                prompt_token_count=prompt_data["prompt_token_count"],
                output_text=output_text,
            )

            cost_tracker.track_llm_cost(
                None,
                input_tokens=usage["prompt_tokens"],
                output_tokens=usage["completion_tokens"],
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
                "context_chunks": prompt_data["chunks"],
            }
        except Exception as exc:
            gemini_llm_breaker._record_failure()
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
                "context_chunks": prompt_data["chunks"],
            }


llm_service = LLMService()
