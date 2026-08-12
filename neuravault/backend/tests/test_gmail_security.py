import pytest
from fastapi import HTTPException

from app.api.v1 import gmail as gmail_api_module


@pytest.mark.asyncio
async def test_gmail_callback_hides_provider_error_details(db_session):
    with pytest.raises(HTTPException) as exc:
        await gmail_api_module.gmail_callback(
            code="unused",
            state=None,
            error="access_denied: user blocked at accounts.google.com",
            db=db_session,
        )

    assert exc.value.status_code == 400
    assert exc.value.detail == "Gmail authentication was cancelled or failed"
    assert "access_denied" not in exc.value.detail


@pytest.mark.asyncio
async def test_gmail_callback_hides_token_exchange_failure_details(
    monkeypatch,
    db_session,
    test_user,
):
    async def fake_exchange_code_for_tokens(code):
        return None

    monkeypatch.setattr(
        gmail_api_module,
        "decode_signed_state_token",
        lambda state, expected_type: {"sub": str(test_user.id)},
    )
    monkeypatch.setattr(
        gmail_api_module.gmail_service,
        "exchange_code_for_tokens",
        fake_exchange_code_for_tokens,
    )

    with pytest.raises(HTTPException) as exc:
        await gmail_api_module.gmail_callback(
            code="oauth-code",
            state="signed-state",
            error=None,
            db=db_session,
        )

    assert exc.value.status_code == 400
    assert exc.value.detail == "Failed to complete Gmail authentication"
