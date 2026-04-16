import pytest
from fastapi.testclient import TestClient

from app.main import app

pytestmark = pytest.mark.asyncio(scope="function")


@pytest.fixture(scope="function")
def client():
    with TestClient(app) as c:
        yield c
