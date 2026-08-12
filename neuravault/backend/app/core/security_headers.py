"""
Security headers middleware for FastAPI.
Implements comprehensive security headers to protect against common web vulnerabilities.
"""
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
from starlette.types import ASGIApp
from typing import Set, Tuple
from app.core.config import settings

# Content Security Policy directives
# SECURITY: All unsafe-inline/eval directives removed to prevent XSS
# SECURITY: Specific subdomains only - no wildcards
# SECURITY: Added Trusted Types for additional XSS protection
CSP_DIRECTIVES = {
    'default-src': ["'self'"],
    'script-src': ["'self'"],
    'style-src': ["'self'"],
    'img-src': [
        "'self'",
        'https://neuravault.app',
        'https://api.neuravault.app',
        'https://cdn.neuravault.app',
        'https://storage.googleapis.com',
        # SECURITY: Specific Google user content subdomains only (no wildcards)
        'https://lh3.googleusercontent.com',  # Google profile pictures
        'https://lh4.googleusercontent.com',
        'https://lh5.googleusercontent.com',
        'https://lh6.googleusercontent.com',
    ],
    'font-src': ["'self'", 'data:'],  # data: OK for fonts (base64 encoded fonts)
    'connect-src': [
        "'self'",
        'https://api.neuravault.app',
        'https://generativelanguage.googleapis.com',  # Gemini API
        'https://oauth2.googleapis.com',  # Google OAuth
        'https://accounts.google.com',  # Google OAuth
    ],
    'frame-ancestors': ["'none'"],
    'base-uri': ["'self'"],
    'form-action': ["'self'"],
    'object-src': ["'none'"],
    'frame-src': ["'none'"],
    'worker-src': ["'self'"],
    'upgrade-insecure-requests': [],
    # Additional protections
    'require-trusted-types-for': ["'script'"],  # Trusted Types API
    'report-uri': ['/api/v1/csp-report'],  # CSP violation reporting
}


def build_csp_header() -> str:
    """Build the Content-Security-Policy header value."""
    directives = []
    for directive, values in CSP_DIRECTIVES.items():
        directives.append(f"{directive} {' '.join(values)}")
    return '; '.join(directives)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Middleware that adds security headers to all responses.
    
    Headers added:
    - X-Frame-Options: Prevents clickjacking
    - X-Content-Type-Options: Prevents MIME sniffing
    - X-XSS-Protection: Legacy XSS filter (for older browsers)
    - Referrer-Policy: Controls referrer information
    - Permissions-Policy: Restricts browser features
    - Content-Security-Policy: Prevents XSS and injection attacks
    - Strict-Transport-Security: Enforces HTTPS (production only)
    """
    
    def __init__(
        self,
        app: ASGIApp,
        production: bool = False,
        allowed_hosts: Set[str] = None,
    ):
        super().__init__(app)
        self.production = production
        self.allowed_hosts = allowed_hosts or {
            'localhost',
            '127.0.0.1',
            'neuravault.app',
            'api.neuravault.app',
        }
    
    async def dispatch(self, request: Request, call_next) -> Response:
        # Skip host validation for health checks
        if request.url.path in ['/health', '/', '/docs', '/openapi.json']:
            response = await call_next(request)
            return response

        # SECURITY: Validate host header (prevent host header injection).
        # Only enforce strict host allowlist when not behind a trusted proxy.
        remote_addr = request.client.host if request.client else None
        host = request.headers.get('host', '').split(':')[0]
        if self.production:
            if remote_addr not in settings.TRUSTED_PROXIES and host not in self.allowed_hosts:
                from fastapi.responses import PlainTextResponse
                return PlainTextResponse(
                    "Invalid host",
                    status_code=400,
                    headers={'X-Frame-Options': 'DENY'}
                )

        response = await call_next(request)
        
        # Prevent clickjacking
        response.headers["X-Frame-Options"] = "DENY"
        
        # Prevent MIME type sniffing
        response.headers["X-Content-Type-Options"] = "nosniff"
        
        # XSS protection for older browsers
        response.headers["X-XSS-Protection"] = "1; mode=block"
        
        # Referrer policy - be careful with referrer information
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        
        # Permissions policy - disable unnecessary browser features
        response.headers["Permissions-Policy"] = (
            "accelerometer=(), "
            "camera=(), "
            "geolocation=(), "
            "gyroscope=(), "
            "magnetometer=(), "
            "microphone=(), "
            "payment=(), "
            "usb=()"
        )
        
        # Content Security Policy
        response.headers["Content-Security-Policy"] = build_csp_header()
        
        # Cache control for sensitive pages
        if request.url.path.startswith('/api/v1/auth'):
            response.headers["Cache-Control"] = "no-store, max-age=0, must-revalidate"
            response.headers["Pragma"] = "no-cache"
        
        # Strict Transport Security (HTTPS only in production)
        if self.production:
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains; preload"
            )
        
        return response
