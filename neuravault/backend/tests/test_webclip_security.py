import pytest
from fastapi import HTTPException

from app.api.v1 import webclip as webclip_module


class FakeResponse:
    def __init__(self, *, text: str, status_code: int = 200, is_redirect: bool = False):
        self.text = text
        self.status_code = status_code
        self.is_redirect = is_redirect

    def raise_for_status(self):
        if self.status_code >= 400:
            request = webclip_module.httpx.Request("GET", "https://example.com")
            response = webclip_module.httpx.Response(
                self.status_code,
                request=request,
            )
            raise webclip_module.httpx.HTTPStatusError(
                "upstream error",
                request=request,
                response=response,
            )


class FakeAsyncClient:
    def __init__(self, *, response: FakeResponse = None, error: Exception = None, captured: dict, **kwargs):
        self._response = response
        self._error = error
        self._captured = captured
        self._captured["client_kwargs"] = kwargs

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    async def get(self, url: str):
        self._captured["requested_url"] = url
        if self._error is not None:
            raise self._error
        return self._response


def login_and_get_csrf(client):
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "test@example.com", "password": "TestPassword123!"},
    )
    csrf_token = response.cookies.get("csrf_token") or client.cookies.get("csrf_token")
    headers = {"X-CSRF-Token": csrf_token} if csrf_token else {}
    return response, headers


@pytest.mark.asyncio
async def test_extract_webpage_content_preserves_redirect_error(monkeypatch):
    captured = {}

    def fake_create_async_client(*, timeout="default", **kwargs):
        captured["timeout"] = timeout
        return FakeAsyncClient(
            response=FakeResponse(text="", status_code=302, is_redirect=True),
            captured=captured,
            **kwargs,
        )

    monkeypatch.setattr(webclip_module, "create_async_client", fake_create_async_client)

    with pytest.raises(HTTPException) as exc:
        await webclip_module.extract_webpage_content("https://example.com/redirect")

    assert captured["timeout"] == "default"
    assert captured["client_kwargs"]["follow_redirects"] is False
    assert exc.value.status_code == 400
    assert exc.value.detail == "Redirecting URLs are not allowed"


@pytest.mark.asyncio
async def test_extract_webpage_content_maps_request_errors(monkeypatch):
    captured = {}
    request = webclip_module.httpx.Request("GET", "https://example.com")

    def fake_create_async_client(*, timeout="default", **kwargs):
        captured["timeout"] = timeout
        return FakeAsyncClient(
            error=webclip_module.httpx.ConnectError("dns blocked", request=request),
            captured=captured,
            **kwargs,
        )

    monkeypatch.setattr(webclip_module, "create_async_client", fake_create_async_client)

    with pytest.raises(HTTPException) as exc:
        await webclip_module.extract_webpage_content("https://example.com/unreachable")

    assert captured["timeout"] == "default"
    assert exc.value.status_code == 400
    assert exc.value.detail == "Blocked or unreachable URL"


@pytest.mark.asyncio
async def test_extract_webpage_content_hides_upstream_status_details(monkeypatch):
    captured = {}

    def fake_create_async_client(*, timeout="default", **kwargs):
        captured["timeout"] = timeout
        return FakeAsyncClient(
            response=FakeResponse(text="", status_code=404),
            captured=captured,
            **kwargs,
        )

    monkeypatch.setattr(webclip_module, "create_async_client", fake_create_async_client)

    with pytest.raises(HTTPException) as exc:
        await webclip_module.extract_webpage_content("https://example.com/missing")

    assert captured["timeout"] == "default"
    assert exc.value.status_code == 502
    assert exc.value.detail == "Failed to fetch URL"


def test_preview_webclip_rejects_internal_hosts_before_fetch(
    monkeypatch,
    client,
    test_user,
):
    called = False

    async def fake_extract_webpage_content(*args, **kwargs):
        nonlocal called
        called = True
        return {
            "title": "Title",
            "description": "",
            "content": "content",
            "url": kwargs.get("url") or args[0],
            "scraped_at": "2026-01-01T00:00:00",
        }

    monkeypatch.setattr(
        webclip_module,
        "extract_webpage_content",
        fake_extract_webpage_content,
    )

    login_response, _ = login_and_get_csrf(client)
    assert login_response.status_code == 200

    response = client.get(
        "/api/v1/webclip/preview",
        params={"url": "http://127.0.0.1/admin"},
    )

    assert response.status_code == 400
    assert called is False


def test_create_webclip_rejects_internal_hosts_before_fetch(
    monkeypatch,
    client,
    test_user,
    test_vault,
):
    called = False

    async def fake_extract_webpage_content(*args, **kwargs):
        nonlocal called
        called = True
        return {
            "title": "Title",
            "description": "",
            "content": "content",
            "url": kwargs.get("url") or args[0],
            "scraped_at": "2026-01-01T00:00:00",
        }

    monkeypatch.setattr(
        webclip_module,
        "extract_webpage_content",
        fake_extract_webpage_content,
    )

    login_response, headers = login_and_get_csrf(client)
    assert login_response.status_code == 200

    response = client.post(
        "/api/v1/webclip",
        json={
            "url": "http://127.0.0.1/admin",
            "vault_id": str(test_vault.id),
            "is_full_page": True,
        },
        headers=headers,
    )

    assert response.status_code == 400
    assert called is False
