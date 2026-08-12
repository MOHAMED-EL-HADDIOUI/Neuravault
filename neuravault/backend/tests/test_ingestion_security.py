import pytest
from fastapi import HTTPException

from app.api.v1 import documents as documents_module
from app.core.paths import UPLOADS_DIR as SHARED_UPLOADS_DIR
from app.services import ingestion as ingestion_module
from app.services.ingestion import IngestionService


class FakeResponse:
    def __init__(self, *, text: str, status_code: int = 200, is_redirect: bool = False):
        self.text = text
        self.status_code = status_code
        self.is_redirect = is_redirect

    def raise_for_status(self):
        if self.status_code >= 400:
            request = ingestion_module.httpx.Request("GET", "https://example.com")
            response = ingestion_module.httpx.Response(
                self.status_code,
                request=request,
            )
            raise ingestion_module.httpx.HTTPStatusError(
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


class FakeSafeAsyncTransport:
    pass


def login_and_get_csrf(client):
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "test@example.com", "password": "TestPassword123!"},
    )
    csrf_token = response.cookies.get("csrf_token") or client.cookies.get("csrf_token")
    headers = {"X-CSRF-Token": csrf_token} if csrf_token else {}
    return response, headers


def test_uploads_dir_is_shared_across_documents_and_ingestion():
    assert documents_module.UPLOADS_DIR == ingestion_module.UPLOADS_DIR
    assert ingestion_module.UPLOADS_DIR == SHARED_UPLOADS_DIR


@pytest.mark.asyncio
async def test_extract_web_content_uses_safe_transport_and_disables_redirects(
    monkeypatch,
    db_session,
):
    captured = {}
    response = FakeResponse(
        text="<html><body><script>alert(1)</script><main>Hello <b>world</b></main></body></html>",
    )

    monkeypatch.setattr(
        ingestion_module,
        "SafeAsyncHTTPTransport",
        FakeSafeAsyncTransport,
    )
    def fake_create_async_client(*, timeout="default", **kwargs):
        captured["timeout"] = timeout
        return FakeAsyncClient(
            response=response,
            captured=captured,
            **kwargs,
        )

    monkeypatch.setattr(ingestion_module, "create_async_client", fake_create_async_client)

    service = IngestionService(db_session)
    content = await service._extract_web_content("https://example.com/article")

    assert captured["timeout"] == "default"
    assert captured["requested_url"] == "https://example.com/article"
    assert captured["client_kwargs"]["follow_redirects"] is False
    assert isinstance(captured["client_kwargs"]["transport"], FakeSafeAsyncTransport)
    assert "alert(1)" not in content
    assert "Hello world" in content


@pytest.mark.asyncio
async def test_extract_web_content_rejects_redirect_responses(monkeypatch, db_session):
    captured = {}
    response = FakeResponse(
        text="",
        status_code=302,
        is_redirect=True,
    )

    def fake_create_async_client(*, timeout="default", **kwargs):
        captured["timeout"] = timeout
        return FakeAsyncClient(
            response=response,
            captured=captured,
            **kwargs,
        )

    monkeypatch.setattr(ingestion_module, "create_async_client", fake_create_async_client)

    service = IngestionService(db_session)

    with pytest.raises(HTTPException) as exc:
        await service._extract_web_content("https://example.com/redirect")

    assert captured["timeout"] == "default"
    assert captured["client_kwargs"]["follow_redirects"] is False
    assert exc.value.status_code == 400
    assert exc.value.detail == "Redirecting URLs are not allowed"


@pytest.mark.asyncio
async def test_extract_web_content_maps_upstream_http_errors(monkeypatch, db_session):
    response = FakeResponse(
        text="",
        status_code=404,
        is_redirect=False,
    )

    def fake_create_async_client(*, timeout="default", **kwargs):
        captured = {}
        captured["timeout"] = timeout
        return FakeAsyncClient(
            response=response,
            captured=captured,
            **kwargs,
        )

    monkeypatch.setattr(ingestion_module, "create_async_client", fake_create_async_client)

    service = IngestionService(db_session)

    with pytest.raises(HTTPException) as exc:
        await service._extract_web_content("https://example.com/missing")

    assert exc.value.status_code == 502
    assert exc.value.detail == "Failed to fetch URL"


@pytest.mark.asyncio
async def test_extract_web_content_hides_request_error_details(monkeypatch, db_session):
    captured = {}
    request = ingestion_module.httpx.Request("GET", "https://example.com")

    def fake_create_async_client(*, timeout="default", **kwargs):
        captured["timeout"] = timeout
        return FakeAsyncClient(
            error=ingestion_module.httpx.ConnectError(
                "dns failure secret-host",
                request=request,
            ),
            captured=captured,
            **kwargs,
        )

    monkeypatch.setattr(ingestion_module, "create_async_client", fake_create_async_client)

    service = IngestionService(db_session)

    with pytest.raises(HTTPException) as exc:
        await service._extract_web_content("https://example.com/unreachable")

    assert captured["timeout"] == "default"
    assert exc.value.status_code == 400
    assert exc.value.detail == "Blocked or unreachable URL"


def test_ingest_from_url_rejects_blocked_internal_hosts(
    monkeypatch,
    client,
    test_user,
    test_vault,
):
    called = False

    async def fake_process_document(self, document):
        nonlocal called
        called = True

    monkeypatch.setattr(
        documents_module.IngestionService,
        "process_document",
        fake_process_document,
    )

    login_response, headers = login_and_get_csrf(client)
    assert login_response.status_code == 200

    response = client.post(
        f"/api/v1/documents/url?vault_id={test_vault.id}",
        data={"url": "http://127.0.0.1/admin"},
        headers=headers,
    )

    assert response.status_code == 400
    assert called is False
