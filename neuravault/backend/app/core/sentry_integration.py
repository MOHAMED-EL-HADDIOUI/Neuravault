"""
Sentry integration for error tracking and performance monitoring.

This module initializes Sentry for production error tracking with:
- Automatic error capture
- Performance monitoring
- Release tracking
- User context
- Custom tags
"""
import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration
from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration
from sentry_sdk.integrations.redis import RedisIntegration
from sentry_sdk.integrations.celery import CeleryIntegration
from sentry_sdk.integrations.logging import LoggingIntegration
import logging

from .config import settings
from .logging import get_logger

logger = get_logger(__name__)


def init_sentry():
    """
    Initialize Sentry SDK for error tracking.

    Only initializes in production environments when SENTRY_DSN is configured.
    """
    sentry_dsn = getattr(settings, 'SENTRY_DSN', None)

    if not sentry_dsn:
        logger.info("sentry_not_configured", message="SENTRY_DSN not set, skipping initialization")
        return

    if settings.ENVIRONMENT not in ("production", "staging"):
        logger.info("sentry_disabled_in_dev", environment=settings.ENVIRONMENT)
        return

    try:
        sentry_sdk.init(
            dsn=sentry_dsn,
            environment=settings.ENVIRONMENT,
            release=getattr(settings, 'APP_VERSION', 'unknown'),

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
            traces_sample_rate=0.1,
            profiles_sample_rate=0.1,

            # Error sampling
            sample_rate=1.0,

            # PII handling
            send_default_pii=False,

            # Hooks
            before_send=before_send_hook,
            before_breadcrumb=before_breadcrumb_hook,

            # Additional options
            attach_stacktrace=True,
            max_breadcrumbs=50,
            debug=False,
        )

        # Set global tags
        sentry_sdk.set_tag("service", "neuravault-backend")
        sentry_sdk.set_tag("environment", settings.ENVIRONMENT)

        logger.info("sentry_initialized", environment=settings.ENVIRONMENT)

    except Exception as e:
        logger.error("sentry_init_failed", error=str(e))


def before_send_hook(event, hint):
    """Filter and modify events before sending to Sentry."""
    # Filter out health check errors
    if event.get("request", {}).get("url", "").endswith("/health"):
        return None

    # Filter out rate limit errors
    if "429" in str(event.get("exception", {}).get("values", [{}])[0].get("type", "")):
        return None

    # Remove sensitive headers
    if "request" in event and "headers" in event["request"]:
        sensitive_headers = ["authorization", "cookie", "x-api-key"]
        for header in sensitive_headers:
            if header in event["request"]["headers"]:
                event["request"]["headers"][header] = "[REDACTED]"

    return event


def before_breadcrumb_hook(crumb, hint):
    """Filter and modify breadcrumbs."""
    # Filter out noisy breadcrumbs
    if crumb.get("category") == "query" and "SELECT 1" in str(crumb.get("message", "")):
        return None

    return crumb


def capture_exception(error: Exception, **context):
    """Manually capture an exception with context."""
    with sentry_sdk.push_scope() as scope:
        for key, value in context.items():
            scope.set_context(key, value)
        sentry_sdk.capture_exception(error)


def set_user_context(user_id: str, email: str = None):
    """Set user context for error tracking."""
    sentry_sdk.set_user({"id": user_id, "email": email})
