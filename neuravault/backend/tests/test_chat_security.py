import json
import uuid

import pytest
from fastapi import HTTPException

from app.api.v1 import chat as chat_module
from app.models.chat import ChatSession


class FakeRAGService:
    def __init__(self, db):
        self.db = db

    async def retrieve_context(self, query, vault_id, top_k):
        return []

    def format_citation(self, chunk, index):
        return {"index": index}


@pytest.mark.asyncio
async def test_send_message_hides_llm_error_details(db_session, test_user, test_vault, monkeypatch):
    session = ChatSession(
        id=uuid.uuid4(),
        vault_id=test_vault.id,
        user_id=test_user.id,
        title="Test Session",
    )
    db_session.add(session)
    db_session.commit()

    class FakeLLMService:
        model_name = "test-model"

        async def generate(self, *args, **kwargs):
            return {
                "ok": False,
                "error": {
                    "type": "provider_error",
                    "message": "OpenAI upstream: invalid_api_key sk-secret",
                },
            }

    monkeypatch.setattr(chat_module, "RAGService", FakeRAGService)
    monkeypatch.setattr(chat_module, "llm_service", FakeLLMService())

    with pytest.raises(HTTPException) as exc:
        await chat_module.send_message(
            session_id=session.id,
            content="hello",
            stream=False,
            current_user=test_user,
            db=db_session,
        )

    assert exc.value.status_code == 502
    assert exc.value.detail == "Failed to generate chat response"
    assert "sk-secret" not in exc.value.detail


@pytest.mark.asyncio
async def test_stream_rag_response_hides_llm_error_event_details(db_session, monkeypatch):
    class FakeLLMService:
        model_name = "test-model"

        async def generate_streaming(self, *args, **kwargs):
            yield {
                "type": "error",
                "error": {
                    "type": "provider_error",
                    "message": "Anthropic upstream exploded with request id req_secret",
                },
            }

    monkeypatch.setattr(chat_module, "RAGService", FakeRAGService)
    monkeypatch.setattr(chat_module, "llm_service", FakeLLMService())

    events = []
    async for item in chat_module.stream_rag_response(
        session_id=uuid.uuid4(),
        query="hello",
        chunks=[],
        db=db_session,
    ):
        events.append(item)

    assert len(events) == 1
    payload = json.loads(events[0].removeprefix("data: ").strip())
    assert payload["type"] == "error"
    assert payload["error"]["type"] == "generation_error"
    assert payload["error"]["message"] == "Failed to generate chat response"
    assert "req_secret" not in events[0]


@pytest.mark.asyncio
async def test_stream_rag_response_hides_unexpected_exception_details(db_session, monkeypatch):
    class FakeLLMService:
        model_name = "test-model"

        async def generate_streaming(self, *args, **kwargs):
            raise RuntimeError("unexpected backend detail secret-token")
            yield  # pragma: no cover

    monkeypatch.setattr(chat_module, "RAGService", FakeRAGService)
    monkeypatch.setattr(chat_module, "llm_service", FakeLLMService())

    events = []
    async for item in chat_module.stream_rag_response(
        session_id=uuid.uuid4(),
        query="hello",
        chunks=[],
        db=db_session,
    ):
        events.append(item)

    assert len(events) == 1
    payload = json.loads(events[0].removeprefix("data: ").strip())
    assert payload["type"] == "error"
    assert payload["error"]["type"] == "stream_error"
    assert payload["error"]["message"] == "Failed to stream response"
    assert "detail" not in payload["error"]
    assert "secret-token" not in events[0]
