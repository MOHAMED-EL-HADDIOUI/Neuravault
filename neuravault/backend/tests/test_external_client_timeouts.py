import pytest

from app.core.config import settings
from app.services import content_moderation as moderation_module
from app.services import gmail as gmail_module


class FakeResponse:
    def __init__(self, *, status_code: int = 200, json_data=None):
        self.status_code = status_code
        self._json_data = json_data or {}

    def json(self):
        return self._json_data

    def raise_for_status(self):
        if self.status_code >= 400:
            request = moderation_module.httpx.Request("POST", "https://example.com")
            response = moderation_module.httpx.Response(
                self.status_code,
                request=request,
            )
            raise moderation_module.httpx.HTTPStatusError(
                "upstream error",
                request=request,
                response=response,
            )


class FakeAsyncClient:
    def __init__(self, *, captured: dict, post_response=None, get_responses=None):
        self._captured = captured
        self._post_response = post_response or FakeResponse()
        self._get_responses = list(get_responses or [])

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    async def post(self, url, **kwargs):
        self._captured["post"] = {"url": url, **kwargs}
        return self._post_response

    async def get(self, url, **kwargs):
        self._captured.setdefault("gets", []).append({"url": url, **kwargs})
        if self._get_responses:
            return self._get_responses.pop(0)
        return FakeResponse()


@pytest.mark.asyncio
async def test_content_moderation_uses_fast_timeout_profile(monkeypatch):
    captured = {}

    def fake_create_async_client(*, timeout="default", **kwargs):
        captured["timeout"] = timeout
        captured["kwargs"] = kwargs
        return FakeAsyncClient(
            captured=captured,
            post_response=FakeResponse(
                json_data={
                    "attributeScores": {
                        "TOXICITY": {"summaryScore": {"value": 0.1}},
                    }
                }
            ),
        )

    monkeypatch.setattr(settings, "PERSPECTIVE_API_KEY", "test-key", raising=False)
    monkeypatch.setattr(moderation_module, "create_async_client", fake_create_async_client)

    scores = await moderation_module.ContentModerationService.analyze_text("hello")

    assert captured["timeout"] == "fast"
    assert "key=test-key" in captured["post"]["url"]
    assert scores["TOXICITY"] == 0.1


@pytest.mark.asyncio
async def test_exchange_code_for_tokens_uses_fast_timeout_profile(monkeypatch):
    captured = {}

    def fake_create_async_client(*, timeout="default", **kwargs):
        captured["timeout"] = timeout
        return FakeAsyncClient(
            captured=captured,
            post_response=FakeResponse(json_data={"access_token": "token"}),
        )

    monkeypatch.setattr(gmail_module, "create_async_client", fake_create_async_client)

    token_data = await gmail_module.exchange_code_for_tokens("auth-code")

    assert captured["timeout"] == "fast"
    assert token_data == {"access_token": "token"}


@pytest.mark.asyncio
async def test_get_gmail_messages_uses_default_timeout_profile(monkeypatch):
    captured = {}

    def fake_create_async_client(*, timeout="default", **kwargs):
        captured["timeout"] = timeout
        return FakeAsyncClient(
            captured=captured,
            get_responses=[
                FakeResponse(json_data={"messages": [{"id": "m1"}]}),
                FakeResponse(
                    json_data={
                        "id": "m1",
                        "threadId": "t1",
                        "payload": {
                            "headers": [
                                {"name": "Subject", "value": "Hello"},
                                {"name": "From", "value": "sender@example.com"},
                                {"name": "To", "value": "user@example.com"},
                            ],
                            "body": {},
                        },
                        "snippet": "Snippet",
                    }
                ),
            ],
        )

    monkeypatch.setattr(gmail_module, "create_async_client", fake_create_async_client)

    messages = await gmail_module.get_gmail_messages("access-token", max_results=10)

    assert captured["timeout"] == "default"
    assert len(captured["gets"]) == 2
    assert messages[0]["subject"] == "Hello"
