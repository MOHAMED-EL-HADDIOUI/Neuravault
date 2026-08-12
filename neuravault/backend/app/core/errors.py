"""
Enhanced error handling with error codes for better debugging and support.

Error codes follow the pattern: ERR_<CATEGORY>_<SPECIFIC>
Categories: AUTH, VAULT, DOC, SEARCH, CHAT, UPLOAD, RATE, VALIDATION
"""
from enum import Enum
from typing import Optional, Dict, Any
from fastapi import HTTPException


class ErrorCode(str, Enum):
    """Standardized error codes for API responses."""

    # Authentication errors (1xxx)
    AUTH_INVALID_CREDENTIALS = "ERR_AUTH_1001"
    AUTH_TOKEN_EXPIRED = "ERR_AUTH_1002"
    AUTH_TOKEN_INVALID = "ERR_AUTH_1003"
    AUTH_USER_NOT_FOUND = "ERR_AUTH_1004"
    AUTH_USER_INACTIVE = "ERR_AUTH_1005"
    AUTH_EMAIL_EXISTS = "ERR_AUTH_1006"
    AUTH_WEAK_PASSWORD = "ERR_AUTH_1007"
    AUTH_RATE_LIMITED = "ERR_AUTH_1008"
    AUTH_RESET_TOKEN_INVALID = "ERR_AUTH_1009"
    AUTH_RESET_TOKEN_EXPIRED = "ERR_AUTH_1010"

    # Vault errors (2xxx)
    VAULT_NOT_FOUND = "ERR_VAULT_2001"
    VAULT_ACCESS_DENIED = "ERR_VAULT_2002"
    VAULT_LIMIT_REACHED = "ERR_VAULT_2003"

    # Document errors (3xxx)
    DOC_NOT_FOUND = "ERR_DOC_3001"
    DOC_ACCESS_DENIED = "ERR_DOC_3002"
    DOC_PROCESSING_FAILED = "ERR_DOC_3003"
    DOC_INVALID_FORMAT = "ERR_DOC_3004"
    DOC_TOO_LARGE = "ERR_DOC_3005"

    # Upload errors (4xxx)
    UPLOAD_FILE_TOO_LARGE = "ERR_UPLOAD_4001"
    UPLOAD_INVALID_TYPE = "ERR_UPLOAD_4002"
    UPLOAD_INVALID_MIME = "ERR_UPLOAD_4003"
    UPLOAD_FAILED = "ERR_UPLOAD_4004"

    # Search errors (5xxx)
    SEARCH_QUERY_EMPTY = "ERR_SEARCH_5001"
    SEARCH_QUERY_TOO_LONG = "ERR_SEARCH_5002"
    SEARCH_INVALID_FILTER = "ERR_SEARCH_5003"
    SEARCH_EMBEDDING_FAILED = "ERR_SEARCH_5004"

    # Chat errors (6xxx)
    CHAT_SESSION_NOT_FOUND = "ERR_CHAT_6001"
    CHAT_MESSAGE_EMPTY = "ERR_CHAT_6002"
    CHAT_LLM_FAILED = "ERR_CHAT_6003"

    # Rate limiting errors (7xxx)
    RATE_LIMIT_EXCEEDED = "ERR_RATE_7001"
    RATE_LIMIT_DAILY = "ERR_RATE_7002"

    # Validation errors (8xxx)
    VALIDATION_FAILED = "ERR_VALIDATION_8001"
    VALIDATION_INVALID_UUID = "ERR_VALIDATION_8002"
    VALIDATION_INVALID_EMAIL = "ERR_VALIDATION_8003"

    # SSRF/Security errors (9xxx)
    SECURITY_SSRF_BLOCKED = "ERR_SECURITY_9001"
    SECURITY_INVALID_URL = "ERR_SECURITY_9002"
    SECURITY_CSRF_INVALID = "ERR_SECURITY_9003"

    # Generic errors
    INTERNAL_ERROR = "ERR_INTERNAL_0001"
    NOT_IMPLEMENTED = "ERR_INTERNAL_0002"


class APIError(HTTPException):
    """
    Enhanced HTTPException with error codes and additional context.

    Usage:
        raise APIError(
            status_code=404,
            error_code=ErrorCode.VAULT_NOT_FOUND,
            message="Vault not found",
            details={"vault_id": vault_id}
        )
    """

    def __init__(
        self,
        status_code: int,
        error_code: ErrorCode,
        message: str,
        details: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None
    ):
        self.error_code = error_code
        self.message = message
        self.details = details or {}

        detail = {
            "error_code": error_code.value,
            "message": message,
            "details": self.details
        }

        super().__init__(status_code=status_code, detail=detail, headers=headers)


# Convenience functions for common errors
def unauthorized_error(message: str = "Not authenticated", error_code: ErrorCode = ErrorCode.AUTH_TOKEN_INVALID):
    """Raise 401 Unauthorized with error code."""
    raise APIError(
        status_code=401,
        error_code=error_code,
        message=message,
        headers={"WWW-Authenticate": "Bearer"}
    )


def forbidden_error(message: str = "Access denied", error_code: ErrorCode = ErrorCode.VAULT_ACCESS_DENIED):
    """Raise 403 Forbidden with error code."""
    raise APIError(
        status_code=403,
        error_code=error_code,
        message=message
    )


def not_found_error(message: str = "Resource not found", error_code: ErrorCode = ErrorCode.DOC_NOT_FOUND):
    """Raise 404 Not Found with error code."""
    raise APIError(
        status_code=404,
        error_code=error_code,
        message=message
    )


def validation_error(message: str, details: Optional[Dict[str, Any]] = None):
    """Raise 422 Validation Error with error code."""
    raise APIError(
        status_code=422,
        error_code=ErrorCode.VALIDATION_FAILED,
        message=message,
        details=details
    )


def rate_limit_error(message: str = "Rate limit exceeded", retry_after: int = 60):
    """Raise 429 Rate Limit with error code."""
    raise APIError(
        status_code=429,
        error_code=ErrorCode.RATE_LIMIT_EXCEEDED,
        message=message,
        headers={"Retry-After": str(retry_after)}
    )


def internal_error(message: str = "Internal server error", details: Optional[Dict[str, Any]] = None):
    """Raise 500 Internal Server Error with error code."""
    raise APIError(
        status_code=500,
        error_code=ErrorCode.INTERNAL_ERROR,
        message=message,
        details=details
    )
