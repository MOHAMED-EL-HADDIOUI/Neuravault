from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.api.v1 import subscriptions as subscriptions_module


def test_build_frontend_url_preserves_base_query_and_checkout_status(monkeypatch):
    monkeypatch.setattr(
        subscriptions_module.settings,
        "FRONTEND_URL",
        "https://app.example.com/base?existing=1",
        raising=False,
    )

    url = subscriptions_module._build_frontend_url(
        "/billing",
        checkout_status="success",
    )

    assert url == "https://app.example.com/billing?existing=1&checkout=success"


def test_build_frontend_url_rejects_absolute_return_path(monkeypatch):
    monkeypatch.setattr(
        subscriptions_module.settings,
        "FRONTEND_URL",
        "https://app.example.com",
        raising=False,
    )

    with pytest.raises(HTTPException) as exc:
        subscriptions_module._build_frontend_url("https://evil.example.com")

    assert exc.value.status_code == 400
    assert exc.value.detail == "Return path must be relative"


def test_raise_stripe_api_error_hides_provider_details():
    with pytest.raises(HTTPException) as exc:
        subscriptions_module._raise_stripe_api_error(
            "create checkout session",
            Exception("No such customer: cus_secret_123"),
        )

    assert exc.value.status_code == 502
    assert exc.value.detail == "Unable to create checkout session. Please try again later."
    assert "cus_secret_123" not in exc.value.detail


@pytest.mark.asyncio
async def test_create_checkout_session_hides_stripe_errors(monkeypatch, test_user):
    class FakeStripeError(Exception):
        pass

    def fake_create(**kwargs):
        raise FakeStripeError("No such customer: cus_secret_456")

    fake_stripe = SimpleNamespace(
        api_key="sk_test_123",
        checkout=SimpleNamespace(
            Session=SimpleNamespace(create=fake_create),
        ),
        error=SimpleNamespace(StripeError=FakeStripeError),
    )

    monkeypatch.setattr(subscriptions_module, "stripe", fake_stripe)
    monkeypatch.setitem(subscriptions_module.PRICES, "pro", "price_pro_123")
    monkeypatch.setattr(
        subscriptions_module.settings,
        "FRONTEND_URL",
        "https://app.example.com",
        raising=False,
    )

    with pytest.raises(HTTPException) as exc:
        await subscriptions_module.create_checkout_session(
            subscriptions_module.CheckoutSession(plan="pro"),
            current_user=test_user,
        )

    assert exc.value.status_code == 502
    assert exc.value.detail == "Unable to create checkout session. Please try again later."
    assert "cus_secret_456" not in exc.value.detail
