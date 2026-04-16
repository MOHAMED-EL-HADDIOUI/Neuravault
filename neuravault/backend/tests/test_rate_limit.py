import pytest
import asyncio
import time
import uuid
from app.core.rate_limit import RateLimitMiddleware, EndpointRateLimit


def test_rate_limit_headers(client):
    for _ in range(5):
        response = client.get("/")
        assert "X-RateLimit-Limit" in response.headers
        assert "X-RateLimit-Remaining" in response.headers
        assert "X-RateLimit-Reset" in response.headers


@pytest.mark.asyncio
async def test_endpoint_rate_limit_decorator():
    limiter = EndpointRateLimit(requests_per_minute=3, requests_per_hour=10)

    class MockRequest:
        def __init__(self):
            self.client = type("obj", (object,), {"host": "127.0.0.1"})()
            self.headers = {}

    request = MockRequest()

    for _ in range(3):
        await limiter(request)

    from fastapi import HTTPException

    with pytest.raises(HTTPException) as exc_info:
        await limiter(request)
    assert exc_info.value.status_code == 429


def test_rate_limit_client_id_generation():
    middleware = RateLimitMiddleware(lambda x: x)

    class MockRequest:
        def __init__(self, forwarded=None, client_host="127.0.0.1"):
            self.headers = {}
            if forwarded:
                self.headers["X-Forwarded-For"] = forwarded
            self.client = type("obj", (object,), {"host": client_host})()

    request1 = MockRequest(forwarded="192.168.1.1, 10.0.0.1")
    client_id1 = middleware._get_client_id(request1)

    request2 = MockRequest(forwarded="192.168.1.2, 10.0.0.1")
    client_id2 = middleware._get_client_id(request2)

    assert client_id1 != client_id2


def test_rate_limit_blocks_after_limit():
    middleware = RateLimitMiddleware(lambda x: x, default_limits={"free": (3, 100)})
    client_id = f"limit_test_{uuid.uuid4().hex[:8]}"
    t = time.time()

    for i in range(3):
        assert middleware._check_rate_limit(client_id, t + i * 0.01, 3, 100)

    assert not middleware._check_rate_limit(client_id, t + 0.05, 3, 100)


def test_rate_limit_sliding_window_resets():
    middleware = RateLimitMiddleware(lambda x: x, default_limits={"free": (3, 100)})
    client_id = f"sliding_{uuid.uuid4().hex[:8]}"

    t = time.time()
    assert middleware._check_rate_limit(client_id, t, 3, 100)
    assert middleware._check_rate_limit(client_id, t + 0.1, 3, 100)
    assert middleware._check_rate_limit(client_id, t + 0.2, 3, 100)
    assert not middleware._check_rate_limit(client_id, t + 0.3, 3, 100)
