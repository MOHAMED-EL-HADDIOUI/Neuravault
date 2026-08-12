"""
CSRF Protection Middleware

Validates CSRF tokens for state-changing requests to prevent
Cross-Site Request Forgery attacks.
"""
from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response, JSONResponse
from typing import Set
import logging

from app.core.security_monitoring import security_monitor, SecurityEventType

logger = logging.getLogger(__name__)

# HTTP methods that modify state and require CSRF protection
STATE_CHANGING_METHODS: Set[str] = {"POST", "PUT", "DELETE", "PATCH"}

# Endpoints that don't need CSRF protection
# (login/register need to work before CSRF token is obtained)
CSRF_EXEMPT_PATHS: Set[str] = {
    "/api/v1/auth/login",
    "/api/v1/auth/register",
    "/api/v1/auth/refresh-csrf",
    "/health",
    "/",
    "/docs",
    "/redoc",
    "/openapi.json",
}


class CSRFMiddleware(BaseHTTPMiddleware):
    """
    CSRF protection middleware.

    Validates that X-CSRF-Token header matches csrf_token cookie
    for all state-changing requests (POST, PUT, DELETE, PATCH).

    Security measures:
    - Constant-time comparison to prevent timing attacks
    - Validates both presence and equality of tokens
    - Exempts authentication endpoints (login/register)
    - Logs CSRF violations for security monitoring
    """

    def __init__(self, app, exempt_paths: Set[str] = None):
        super().__init__(app)
        self.exempt_paths = exempt_paths or CSRF_EXEMPT_PATHS

    async def dispatch(self, request: Request, call_next) -> Response:
        # Skip CSRF check for safe methods (GET, HEAD, OPTIONS)
        if request.method not in STATE_CHANGING_METHODS:
            return await call_next(request)

        # Skip CSRF check for exempt paths
        if request.url.path in self.exempt_paths:
            return await call_next(request)

        # Get CSRF token from cookie
        csrf_cookie = request.cookies.get("csrf_token")

        # Get CSRF token from header
        csrf_header = request.headers.get("X-CSRF-Token") or request.headers.get("x-csrf-token")

        # Validate CSRF token presence
        if not csrf_cookie:
            # ✅ SECURITY: Log CSRF violation
            security_monitor.log_event(
                SecurityEventType.CSRF_VIOLATION,
                {
                    "path": request.url.path,
                    "method": request.method,
                    "ip": request.client.host if request.client else "unknown",
                    "reason": "missing_cookie"
                },
                severity="warning"
            )
            logger.warning(
                f"CSRF validation failed: Missing cookie. "
                f"Path: {request.url.path}, Method: {request.method}, "
                f"Client: {request.client.host if request.client else 'unknown'}"
            )
            return JSONResponse(
                status_code=403,
                content={"detail": "CSRF token missing. Please refresh the page and try again."}
            )

        if not csrf_header:
            # ✅ SECURITY: Log CSRF violation
            security_monitor.log_event(
                SecurityEventType.CSRF_VIOLATION,
                {
                    "path": request.url.path,
                    "method": request.method,
                    "ip": request.client.host if request.client else "unknown",
                    "reason": "missing_header"
                },
                severity="warning"
            )
            logger.warning(
                f"CSRF validation failed: Missing header. "
                f"Path: {request.url.path}, Method: {request.method}, "
                f"Client: {request.client.host if request.client else 'unknown'}"
            )
            return JSONResponse(
                status_code=403,
                content={"detail": "CSRF token missing. Please refresh the page and try again."}
            )

        # Validate CSRF token equality using constant-time comparison
        # This prevents timing attacks that could leak token information
        if not self._constant_time_compare(csrf_cookie, csrf_header):
            # ✅ SECURITY: Log CSRF violation
            security_monitor.log_event(
                SecurityEventType.CSRF_VIOLATION,
                {
                    "path": request.url.path,
                    "method": request.method,
                    "ip": request.client.host if request.client else "unknown",
                    "reason": "token_mismatch"
                },
                severity="warning"
            )
            logger.warning(
                f"CSRF validation failed: Token mismatch. "
                f"Path: {request.url.path}, Method: {request.method}, "
                f"Client: {request.client.host if request.client else 'unknown'}"
            )
            return JSONResponse(
                status_code=403,
                content={"detail": "CSRF token invalid. Please refresh the page and try again."}
            )

        # CSRF validation passed, proceed with request
        return await call_next(request)

    @staticmethod
    def _constant_time_compare(a: str, b: str) -> bool:
        """
        Compare two strings in constant time to prevent timing attacks.

        Standard string comparison (a == b) can leak information about
        how many characters match through timing differences.
        """
        if len(a) != len(b):
            return False

        result = 0
        for x, y in zip(a, b):
            result |= ord(x) ^ ord(y)

        return result == 0
