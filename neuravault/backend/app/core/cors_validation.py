"""
Enhanced CORS Validation Middleware

HIGH PRIORITY SECURITY FIX: Prevents CORS misconfiguration attacks
by validating Origin header against strict allowlist.

This adds an additional layer of security before the standard CORS middleware.
"""
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
from fastapi import Request
from typing import List, Set
import logging

logger = logging.getLogger(__name__)


class StrictCORSMiddleware(BaseHTTPMiddleware):
    """
    Strict CORS validation middleware.

    Security features:
    - Validates Origin header against exact allowlist
    - Blocks requests from unauthorized origins
    - Logs rejected origins for security monitoring
    - Prevents CORS misconfiguration attacks

    This middleware should be added BEFORE the standard CORSMiddleware
    to provide defense-in-depth.
    """

    def __init__(self, app, allowed_origins: List[str]):
        super().__init__(app)
        self.allowed_origins: Set[str] = set(allowed_origins)

        # Log configured origins for audit
        logger.info(
            "strict_cors_initialized",
            allowed_origins_count=len(self.allowed_origins),
            origins=list(self.allowed_origins)
        )

    async def dispatch(self, request: Request, call_next):
        """
        Validate Origin header before processing request.

        Security checks:
        - Origin must be in exact allowlist (no wildcards)
        - Case-sensitive matching
        - Logs all rejected origins
        """
        origin = request.headers.get("origin")

        # If Origin header is present, validate it
        if origin:
            if origin not in self.allowed_origins:
                # Log security event
                logger.warning(
                    "cors_origin_rejected",
                    origin=origin,
                    path=request.url.path,
                    method=request.method,
                    client_ip=request.client.host if request.client else "unknown",
                    user_agent=request.headers.get("user-agent", "unknown")
                )

                # Return 403 Forbidden
                return Response(
                    content="Origin not allowed",
                    status_code=403,
                    headers={
                        "Content-Type": "text/plain",
                        "X-Content-Type-Options": "nosniff"
                    }
                )

        # Origin is valid or not present, continue processing
        response = await call_next(request)
        return response


def validate_cors_configuration(allowed_origins: str) -> List[str]:
    """
    Validate and parse CORS origins configuration.

    Security checks:
    - No wildcard origins (*)
    - Valid URL format (http:// or https://)
    - No localhost in production
    - No non-HTTPS in production (except localhost)

    Args:
        allowed_origins: Comma-separated list of origins

    Returns:
        List of validated origin strings

    Raises:
        ValueError: If configuration is invalid
    """
    import os
    import re

    origins = [o.strip() for o in allowed_origins.split(",") if o.strip()]
    validated_origins = []

    # Get environment
    env = os.getenv("ENVIRONMENT", "development").lower()
    is_production = env in ("production", "prod", "live", "staging")

    for origin in origins:
        # Check for wildcard
        if "*" in origin:
            raise ValueError(
                f"Wildcard CORS origin not allowed: {origin}. "
                "Specify exact origins for security."
            )

        # Validate URL format
        if not origin.startswith(("http://", "https://")):
            raise ValueError(
                f"Invalid CORS origin format: {origin}. "
                "Must start with http:// or https://"
            )

        # Check for localhost in production
        if is_production:
            if "localhost" in origin or "127.0.0.1" in origin:
                raise ValueError(
                    f"Localhost origin not allowed in production: {origin}"
                )

            # Warn about non-HTTPS in production
            if origin.startswith("http://"):
                logger.warning(
                    "non_https_origin_in_production",
                    origin=origin,
                    message="Non-HTTPS origin in production is insecure"
                )

        # Validate origin doesn't contain path or query
        if re.search(r'https?://[^/]+/.+', origin):
            raise ValueError(
                f"CORS origin should not contain path: {origin}. "
                "Use only scheme + host + port (e.g., https://example.com)"
            )

        validated_origins.append(origin)

    if not validated_origins:
        raise ValueError("At least one CORS origin must be configured")

    return validated_origins


# Example usage in main.py:
"""
from app.core.cors_validation import StrictCORSMiddleware, validate_cors_configuration

# Validate and parse origins
ALLOWED_ORIGINS = validate_cors_configuration(settings.ALLOWED_ORIGINS)

# Add strict CORS validation BEFORE standard CORS middleware
app.add_middleware(
    StrictCORSMiddleware,
    allowed_origins=ALLOWED_ORIGINS
)

# Then add standard CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
    allow_headers=["Authorization", "Content-Type", "X-Requested-With", "X-CSRF-Token"],
    expose_headers=["X-RateLimit-Limit", "X-RateLimit-Remaining", "X-RateLimit-Reset"],
    max_age=600,
)
"""
