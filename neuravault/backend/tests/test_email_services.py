from datetime import datetime, timedelta

import pytest
from pydantic import ValidationError

from app.core.config import Settings, settings
from app.services import email_verification as email_verification_module
from app.services.email_template import send_email
from app.services.email_verification import EmailVerificationService

TEST_JWT_SECRET = "zY7!4kLmN2@pQrS8#tUvW6$xY9&abCdEfGhIjKlMnOpQrStUvWxYz12345"


class DummySMTP:
    def __init__(self, host: str, port: int):
        self.host = host
        self.port = port
        self.started_tls = False
        self.logged_in = None
        self.sent_messages = []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def starttls(self):
        self.started_tls = True

    def login(self, username: str, password: str):
        self.logged_in = (username, password)

    def send_message(self, message):
        self.sent_messages.append(message)


def build_settings(frontend_url: str) -> Settings:
    return Settings(
        GOOGLE_API_KEY="test-google-api-key-1234567890",
        DATABASE_URL="postgresql://user:pass@localhost/testdb",
        JWT_SECRET=TEST_JWT_SECRET,
        FRONTEND_URL=frontend_url,
        ENVIRONMENT="development",
        ALLOWED_ORIGINS="http://localhost:3000",
    )


def test_settings_normalize_frontend_url():
    configured = build_settings("https://app.example.com/workspace/")

    assert configured.FRONTEND_URL == "https://app.example.com/workspace"


def test_settings_reject_unsafe_frontend_url():
    with pytest.raises(ValidationError):
        build_settings("javascript:alert(1)")


def test_build_verification_url_uses_safe_base_and_encoded_token(monkeypatch):
    monkeypatch.setattr(
        settings,
        "FRONTEND_URL",
        "https://app.example.com/workspace/?ignored=1#fragment",
        raising=False,
    )

    url = EmailVerificationService.build_verification_url("token/with?chars")

    assert (
        url
        == "https://app.example.com/workspace/verify-email?token=token%2Fwith%3Fchars"
    )


def test_send_verification_email_rejects_unsafe_frontend_url(monkeypatch):
    monkeypatch.setattr(
        settings,
        "FRONTEND_URL",
        "javascript:alert(1)",
        raising=False,
    )

    called = False

    def fake_send_email(**kwargs):
        nonlocal called
        called = True
        return True

    monkeypatch.setattr(email_verification_module, "send_email", fake_send_email)

    assert (
        EmailVerificationService.send_verification_email(
            "user@example.com",
            "token-value",
        )
        is False
    )
    assert called is False


def test_send_verification_email_includes_html_and_text_links(monkeypatch):
    monkeypatch.setattr(
        settings,
        "FRONTEND_URL",
        "https://app.example.com",
        raising=False,
    )

    captured = {}

    def fake_send_email(**kwargs):
        captured.update(kwargs)
        return True

    monkeypatch.setattr(email_verification_module, "send_email", fake_send_email)

    sent = EmailVerificationService.send_verification_email(
        "user@example.com",
        "secure-token",
    )

    assert sent is True
    assert captured["to_email"] == "user@example.com"
    assert captured["subject"] == "Verify your Neuravault email"
    assert (
        "https://app.example.com/verify-email?token=secure-token"
        in captured["html_content"]
    )
    assert (
        "https://app.example.com/verify-email?token=secure-token"
        in captured["text_content"]
    )


def test_verify_email_clears_expired_token(db_session, test_user):
    test_user.is_verified = False
    test_user.email_verification_token = EmailVerificationService.hash_token(
        "expired-token"
    )
    test_user.email_verification_token_expires = datetime.utcnow() - timedelta(hours=1)
    db_session.commit()

    verified_user = EmailVerificationService.verify_email(db_session, "expired-token")

    assert verified_user is None
    db_session.refresh(test_user)
    assert test_user.email_verification_token is None
    assert test_user.email_verification_token_expires is None


def test_resend_verification_email_keeps_existing_token_on_send_failure(
    monkeypatch,
    db_session,
    test_user,
):
    previous_expiry = datetime.utcnow() + timedelta(hours=1)
    previous_token = EmailVerificationService.hash_token("existing-token")
    test_user.is_verified = False
    test_user.email_verification_token = previous_token
    test_user.email_verification_token_expires = previous_expiry
    db_session.commit()

    monkeypatch.setattr(
        EmailVerificationService,
        "send_verification_email",
        lambda email, token: False,
    )

    resent = EmailVerificationService.resend_verification_email(db_session, test_user)

    assert resent is False
    db_session.refresh(test_user)
    assert test_user.email_verification_token == previous_token
    assert test_user.email_verification_token_expires == previous_expiry


def test_send_email_attaches_plaintext_and_html_parts(monkeypatch):
    smtp_client = DummySMTP("smtp.example.com", 587)

    monkeypatch.setattr(settings, "SMTP_HOST", "smtp.example.com", raising=False)
    monkeypatch.setattr(settings, "SMTP_PORT", 587, raising=False)
    monkeypatch.setattr(settings, "SMTP_USER", "smtp-user", raising=False)
    monkeypatch.setattr(settings, "SMTP_PASS", "smtp-pass", raising=False)
    monkeypatch.setattr(settings, "SMTP_FROM", "noreply@example.com", raising=False)
    monkeypatch.setattr(
        "app.services.email_template.smtplib.SMTP",
        lambda host, port: smtp_client,
    )

    sent = send_email(
        to_email="user@example.com",
        subject="Subject",
        html_content="<p>Hello</p>",
        text_content="Hello",
    )

    assert sent is True
    assert smtp_client.started_tls is True
    assert smtp_client.logged_in == ("smtp-user", "smtp-pass")
    assert len(smtp_client.sent_messages) == 1

    payload = smtp_client.sent_messages[0].get_payload()
    assert [part.get_content_type() for part in payload] == ["text/plain", "text/html"]
    assert payload[0].get_payload(decode=True).decode() == "Hello"
    assert "<p>Hello</p>" in payload[1].get_payload(decode=True).decode()
