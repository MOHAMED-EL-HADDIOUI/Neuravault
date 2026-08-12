"""
API client helpers with timeout configuration.

Prevents hanging requests by setting reasonable timeouts.
"""
import httpx
from typing import Any

# Default timeouts (in seconds)
DEFAULT_TIMEOUT = 30.0
CONNECT_TIMEOUT = 10.0
READ_TIMEOUT = 30.0
WRITE_TIMEOUT = 30.0
POOL_TIMEOUT = 10.0


class TimeoutConfig:
    """HTTP timeout configuration."""

    def __init__(
        self,
        connect: float = CONNECT_TIMEOUT,
        read: float = READ_TIMEOUT,
        write: float = WRITE_TIMEOUT,
        pool: float = POOL_TIMEOUT,
    ):
        self.connect = connect
        self.read = read
        self.write = write
        self.pool = pool

    def to_httpx_timeout(self) -> httpx.Timeout:
        """Convert to httpx.Timeout object."""
        return httpx.Timeout(
            connect=self.connect,
            read=self.read,
            write=self.write,
            pool=self.pool,
        )


# Predefined timeout configurations
TIMEOUTS = {
    "default": TimeoutConfig(),
    "fast": TimeoutConfig(connect=5.0, read=10.0, write=10.0, pool=5.0),
    "slow": TimeoutConfig(connect=15.0, read=60.0, write=60.0, pool=15.0),
    "embedding": TimeoutConfig(connect=10.0, read=60.0, write=30.0, pool=10.0),
    "llm": TimeoutConfig(connect=10.0, read=120.0, write=30.0, pool=10.0),
}


def get_timeout(name: str = "default") -> httpx.Timeout:
    """
    Get a predefined timeout configuration.

    Args:
        name: Timeout configuration name (default, fast, slow, embedding, llm)

    Returns:
        httpx.Timeout object
    """
    config = TIMEOUTS.get(name, TIMEOUTS["default"])
    return config.to_httpx_timeout()


def create_async_client(timeout: str = "default", **kwargs) -> httpx.AsyncClient:
    """
    Create an AsyncClient with one of the predefined timeout profiles.

    Args:
        timeout: Timeout configuration name
        **kwargs: Additional AsyncClient options

    Returns:
        Configured httpx.AsyncClient
    """
    return httpx.AsyncClient(timeout=get_timeout(timeout), **kwargs)


async def make_request_with_timeout(
    method: str,
    url: str,
    timeout: str = "default",
    **kwargs
) -> httpx.Response:
    """
    Make an HTTP request with timeout.

    Args:
        method: HTTP method (GET, POST, etc.)
        url: Request URL
        timeout: Timeout configuration name
        **kwargs: Additional arguments for httpx.request

    Returns:
        HTTP response

    Raises:
        httpx.TimeoutException: If request times out
    """
    async with create_async_client(timeout=timeout) as client:
        response = await client.request(method, url, **kwargs)
        return response
