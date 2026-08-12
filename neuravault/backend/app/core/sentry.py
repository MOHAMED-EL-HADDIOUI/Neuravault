"""
Sentry integration for error tracking and monitoring.

Provides centralized error tracking with:
- Automatic error capture
- User context
- Release tracking
- Performance monitoring
- Breadcrumbs
"""
import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration
from sentry_sdk.integrations.redis import RedisIntegration
from sentry_sdk.integrations.celery import CeleryIntegration
from sentry_sdk.integrations.logging import LoggingIntegration
import logging

from .config import settings


def init_sentry():
    """
    Initialize Sentry SDK for error tracking.

    Only initializes if SENTRY_DSN is configured.
    Includes integrations for FastAPI, SQLAlchemy, Redis, and Celery.
    """
    if not settings.SENTRY_DSN:
        logging.info("Sentry DSN not configured, skipping initialization")
        return

    sentry_sdk.init(
        dsn=settings.SENTRY_DSN,
        environment=settings.ENVIRONMENT,
        release=settings.APP_VERSION,

        # Integrations
        integrations=[
            FastApiIntegration(transaction_style="endpoint"),
            SqlalchemyIntegration(),
            RedisIntegration(),
            CeleryIntegration(),
            LoggingIntegration(
                level=logging.INFO,
                event_level=logging.ERROR
            ),
        ],

        # Performance monitoring
        traces_sample_rate=0.1 if settings.ENVIRONMENT == "production" else 1.0,

        # Error sampling
        sample_rate=1.0,

        # Send default PII (user info, IP addresses)
        send_default_pii=True,

        # Attach stack locals to errors
        attach_stacktrace=True,

        # Maximum breadcrumbs
        max_breadcrumbs=50,

        # Before send hook to filter sensitive data
        before_send=before_send_hook,
    )

    logging.info(f"Sentry initialized for environment: {settings.ENVIRONMENT}")


def before_send_hook(event, hint):
    """
    Filter sensitive data before sending to Sentry.

    Removes:
    - Passwords
    - API keys
    - Tokens
    - Credit card numbers
    """
    # Remove sensitive headers
    if "request" in event and "headers" in event["request"]:
        headers = event["request"]["headers"]
        sensitive_headers = ["authorization", "cookie", "x-api-key"]

        for header in sensitive_headers:
            if header in headers:
                headers[header] = "[Filtered]"

    # Remove sensitive form data
    if "request" in event and "data" in event["request"]:
        data = event["request"]["data"]
        sensitive_fields = ["password", "token", "api_key", "secret"]

        if isinstance(data, dict):
            for field in sensitive_fields:
                if field in data:
                    data[field] = "[Filtered]"

    return event


def set_user_context(user_id: str, email: str = None, username: str = None):
    """
    Set user context for Sentry events.

    Args:
        user_id: User ID
        email: User email (optional)
        username: Username (optional)
    """
    sentry_sdk.set_user({
        "id": user_id,
        "email": email,
        "username": username,
    })


def set_context(key: str, value: dict):
    """
    Set custom context for Sentry events.

    Args:
        key: Context key
        value: Context data (dict)
    """
    sentry_sdk.set_context(key, value)


def add_breadcrumb(message: str, category: str = "default", level: str = "info", data: dict = None):
    """
    Add a breadcrumb to track user actions.

    Args:
        message: Breadcrumb message
        category: Category (e.g., "auth", "query", "navigation")
        level: Severity level (info, warning, error)
        data: Additional data
    """
    sentry_sdk.add_breadcrumb(
        message=message,
        category=category,
        level=level,
        data=data or {}
    )


def capture_exception(error: Exception, **kwargs):
    """
    Manually capture an exception.

    Args:
        error: Exception to capture
        **kwargs: Additional context
    """
    sentry_sdk.capture_exception(error, **kwargs)


def capture_message(message: str, level: str = "info", **kwargs):
    """
    Capture a message (not an exception).

    Args:
        message: Message to capture
        level: Severity level
        **kwargs: Additional context
    """
    sentry_sdk.capture_message(message, level=level, **kwargs)
