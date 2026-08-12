"""
Request size limits middleware to prevent DoS attacks.
"""
from fastapi import Request, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp


class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    """
    Middleware to limit request body size and prevent DoS attacks.

    Limits:
    - Default: 10MB for most endpoints
    - File uploads: 50MB (handled separately in upload endpoints)
    - JSON payloads: 1MB
    """

    def __init__(
        self,
        app: ASGIApp,
        max_body_size: int = 10 * 1024 * 1024,  # 10MB default
        max_json_size: int = 1 * 1024 * 1024,   # 1MB for JSON
    ):
        super().__init__(app)
        self.max_body_size = max_body_size
        self.max_json_size = max_json_size

    async def dispatch(self, request: Request, call_next):
        # Check Content-Length header
        content_length = request.headers.get("content-length")

        if content_length:
            content_length = int(content_length)

            # Different limits for different content types
            content_type = request.headers.get("content-type", "")

            # File uploads get higher limit (handled in upload endpoint)
            if "multipart/form-data" in content_type:
                max_size = 50 * 1024 * 1024  # 50MB
            # JSON payloads get lower limit
            elif "application/json" in content_type:
                max_size = self.max_json_size
            else:
                max_size = self.max_body_size

            if content_length > max_size:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail=f"Request body too large. Maximum size: {max_size / (1024*1024):.1f}MB"
                )

        response = await call_next(request)
        return response
