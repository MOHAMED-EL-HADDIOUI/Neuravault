"""
Authentication API endpoints with security hardening.

Security features:
- HttpOnly cookies for token storage
- CSRF protection
- Rate limiting on auth endpoints
- Secure password hashing with bcrypt
- Token expiration enforcement
"""
from fastapi import APIRouter, Depends, HTTPException, Body, Response, Cookie, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy import func
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr, Field, field_validator
from uuid import UUID
from typing import Optional, Dict, List, Any
import json
import re
import secrets
from datetime import datetime, timezone

from app.core.database import get_db
from app.core.config import settings
from app.core.security_monitoring import security_monitor, SecurityEventType
from app.models.user import User
from app.services.auth import (
    hash_password,
    verify_password,
    create_access_token,
    blacklist_token,
    is_token_blacklisted,
    is_user_token_revoked,
    revoke_all_user_tokens,
    decode_token,
)
from app.services.two_factor import TwoFactorService

router = APIRouter(prefix="/auth", tags=["auth"])
security = HTTPBearer(auto_error=False)


# Rate limiting for auth endpoints
from functools import wraps
from app.core.redis_rate_limit import check_rate_limit

_AUTH_RATE_LIMIT = 5 # requests
_AUTH_RATE_WINDOW = 300 # 5 minutes in seconds

# Separate rate limit for password reset (stricter)
_PASSWORD_RESET_LIMIT = 3  # Only 3 attempts
_PASSWORD_RESET_WINDOW = 3600  # Per hour (not 5 minutes)


def rate_limit_password_reset(func):
    """Stricter rate limiting for password reset to prevent abuse."""
    @wraps(func)
    async def wrapper(*args, **kwargs):
        request = kwargs.get("request")

        # Get email from request body
        if request:
            try:
                body = await request.json()
                email = body.get("email", "")
            except Exception:
                email = ""

            client_ip = request.client.host if request.client else "unknown"
        else:
            client_ip = "unknown"
            email = ""

        # Rate limit by both IP and email to prevent abuse
        rate_key = f"{client_ip}:{email}"
        is_limited, retry_after, _ = check_rate_limit(
            identifier=rate_key,
            max_requests=_PASSWORD_RESET_LIMIT,
            window_seconds=_PASSWORD_RESET_WINDOW,
            key_prefix="rate_limit:auth:password_reset",
        )

        if is_limited:
            # Log potential abuse
            import logging
            logger = logging.getLogger(__name__)
            logger.warning(
                "password_reset_rate_limit_exceeded",
                extra={"ip": client_ip, "email": email}
            )
            raise HTTPException(
                status_code=429,
                detail="Too many password reset attempts. Please try again in 1 hour.",
                headers={"Retry-After": str(retry_after or _PASSWORD_RESET_WINDOW)}
            )

        return await func(*args, **kwargs)
    return wrapper


def rate_limit_auth(func):
    """Rate limiting decorator for auth endpoints."""
    @wraps(func)
    async def wrapper(*args, **kwargs):
        request = kwargs.get("request")
        if request:
            # SECURITY: Use direct client IP for auth rate limiting.
            # Never trust X-Forwarded-For here � auth endpoints must be
            # rate-limited by the actual connecting IP, not upstream headers.
            client_ip = request.client.host if request.client else "unknown"
        else:
            client_ip = "unknown"

        is_limited, retry_after, _ = check_rate_limit(
            identifier=client_ip,
            max_requests=_AUTH_RATE_LIMIT,
            window_seconds=_AUTH_RATE_WINDOW,
            key_prefix="rate_limit:auth:login",
        )

        if is_limited:
            raise HTTPException(
                status_code=429,
                detail="Too many authentication attempts. Please try again later.",
                headers={"Retry-After": str(retry_after or _AUTH_RATE_WINDOW)}
            )

        return await func(*args, **kwargs)
    return wrapper


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    name: Optional[str] = None

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v: str) -> str:
        # SECURITY: Enforce password complexity to prevent weak password attacks
        if not re.search(r"[A-Z]", v):
            raise ValueError(
                "Password must contain at least one uppercase letter"
            )
        if not re.search(r"[a-z]", v):
            raise ValueError(
                "Password must contain at least one lowercase letter"
            )
        if not re.search(r"\d", v):
            raise ValueError("Password must contain at least one digit")
        if not re.search(r"[!@#$%^&*()_+\-=\[\]{}|;':\",.<>?/\\`~]", v):
            raise ValueError(
                "Password must contain at least one special character"
            )
        # Block common weak passwords (case-insensitive)
        weak_passwords = {
            "password", "password123", "password1", "12345678", "123456789",
            "qwerty", "qwerty123", "admin", "admin123", "letmein",
            "welcome", "welcome1", "monkey", "dragon", "master",
            "login", "login123", "passw0rd", "p@ssword", "p@ssw0rd",
        }
        if v.lower() in weak_passwords:
            raise ValueError(
                "Password is too common, please choose a stronger one"
            )
        return v


class UserLogin(BaseModel):
    email: EmailStr
    password: str
    otp_code: Optional[str] = Field(default=None, min_length=6, max_length=16)


class UserResponse(BaseModel):
    id: str
    email: str
    name: Optional[str]
    plan: str
    avatar_url: Optional[str] = None
    created_at: Optional[str] = None
    is_verified: bool = False


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class ProfileStatsResponse(BaseModel):
    total_vaults: int
    shared_vaults: int
    total_documents: int
    total_words: int
    storage_used_mb: float


def create_csrf_token() -> str:
    """Generate a secure CSRF token."""
    return secrets.token_urlsafe(32)


def get_samesite_policy() -> str:
    """
    Get appropriate SameSite policy based on environment.

    Returns 'lax' instead of 'strict' because:
    1. CSRF protection is handled by CSRF tokens (double-submit cookie pattern)
    2. OAuth flows require 'lax' or 'none' to work properly
    3. 'strict' breaks legitimate cross-origin flows (Google OAuth, etc.)
    4. 'lax' still provides good CSRF protection for state-changing operations

    Security: We use 'lax' with CSRF tokens for defense in depth.
    """
    return "lax"


class AuthDeps:
    """Authentication dependencies with cookie and header support."""

    @staticmethod
    async def get_current_user(
        credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
        access_token: Optional[str] = Cookie(None),
        db: Session = Depends(get_db),
        request: Request = None,
    ) -> User:
        """
        Get current authenticated user.
        Supports both Bearer token header and HttpOnly cookie.
        Cookie is preferred for web clients, header for API clients.

        Security: Checks token blacklist to prevent use of revoked tokens.
        """
        # Try cookie first (for web clients)
        token = access_token

        # Fall back to Authorization header (for API clients)
        if not token and credentials:
            token = credentials.credentials

        if not token:
            raise HTTPException(
                status_code=401,
                detail="Not authenticated",
                headers={"WWW-Authenticate": "Bearer"},
            )

        # ✅ SECURITY FIX: Check if token is blacklisted
        if is_token_blacklisted(token):
            raise HTTPException(
                status_code=401,
                detail="Token has been revoked",
                headers={"WWW-Authenticate": "Bearer"},
            )

        payload = decode_token(token)

        if not payload or not payload.get("sub"):
            raise HTTPException(
                status_code=401,
                detail="Invalid or expired token",
                headers={"WWW-Authenticate": "Bearer"},
            )

        if is_user_token_revoked(str(payload["sub"]), payload):
            raise HTTPException(
                status_code=401,
                detail="Token has been revoked",
                headers={"WWW-Authenticate": "Bearer"},
            )

        user = db.query(User).filter(User.id == UUID(str(payload["sub"]))).first()

        if not user:
            raise HTTPException(
                status_code=401,
                detail="User not found",
                headers={"WWW-Authenticate": "Bearer"},
            )

        if not user.is_active:
            raise HTTPException(status_code=403, detail="User account is inactive")

        return user


get_current_user = AuthDeps.get_current_user


@router.post("/register", response_model=TokenResponse)
@rate_limit_auth
async def register(
    user_data: UserCreate, 
    response: Response,
    db: Session = Depends(get_db),
    request: Request = None,
):
    """
    Register a new user with secure cookie handling.
    """
    # Check if email already exists
    existing_user = db.query(User).filter(User.email == user_data.email).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")

    # Create new user
    user = User(
        email=user_data.email,
        hashed_password=hash_password(user_data.password),
        name=user_data.name,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # Generate token
    access_token = create_access_token(
        {"sub": str(user.id), "email": user.email, "plan": user.plan.value}
    )

    # Set HttpOnly cookie for web clients
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=settings.ENVIRONMENT == "production",  # HTTPS only in production
        samesite=get_samesite_policy(),  # 'lax' for OAuth compatibility with CSRF tokens
        max_age=settings.JWT_EXPIRY_HOURS * 3600,
        path="/",
        domain="localhost" if settings.ENVIRONMENT != "production" else None,  # Allow cross-port in dev
    )

    # Set CSRF token cookie (not HttpOnly so JS can read it)
    csrf_token = create_csrf_token()
    response.set_cookie(
        key="csrf_token",
        value=csrf_token,
        httponly=False,  # nosemgrep: python.fastapi.web.fastapi-cookie-httponly-false.fastapi-cookie-httponly-false - JS needs to read this for CSRF header
        secure=settings.ENVIRONMENT == "production",
        samesite=get_samesite_policy(),  # 'lax' for OAuth compatibility
        max_age=settings.JWT_EXPIRY_HOURS * 3600,
        path="/",
        domain="localhost" if settings.ENVIRONMENT != "production" else None,  # Allow cross-port in dev
    )

    return TokenResponse(
        access_token=access_token,
        user=UserResponse(
            id=str(user.id),
            email=user.email,
            name=user.name,
            plan=user.plan.value,
            avatar_url=user.avatar_url,
            created_at=str(user.created_at) if user.created_at else None,
            is_verified=user.is_verified,
        ),
    )


@router.post("/login", response_model=TokenResponse)
@rate_limit_auth
async def login(
    credentials: UserLogin,
    response: Response,
    db: Session = Depends(get_db),
    request: Request = None,
):
    """
    Authenticate user and return JWT token with secure cookie handling.
    """
    user = db.query(User).filter(User.email == credentials.email).first()

    if not user or not verify_password(credentials.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    if not user.is_active:
        raise HTTPException(status_code=403, detail="User account is inactive")

    otp_code = credentials.otp_code.strip() if credentials.otp_code else None
    if user.totp_enabled:
        if not otp_code:
            raise HTTPException(status_code=401, detail="Two-factor authentication code required")
        if not TwoFactorService.consume_code(db, user, otp_code):
            raise HTTPException(status_code=401, detail="Invalid two-factor authentication code")

    access_token = create_access_token(
        {"sub": str(user.id), "email": user.email, "plan": user.plan.value}
    )

    # Set HttpOnly cookie
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=settings.ENVIRONMENT == "production",
        samesite=get_samesite_policy(),  # 'lax' for OAuth compatibility
        max_age=settings.JWT_EXPIRY_HOURS * 3600,
        path="/",
        domain="localhost" if settings.ENVIRONMENT != "production" else None,  # Allow cross-port in dev
    )

    # Set CSRF token
    csrf_token = create_csrf_token()
    response.set_cookie(
        key="csrf_token",
        value=csrf_token,
        httponly=False,  # nosemgrep: python.fastapi.web.fastapi-cookie-httponly-false.fastapi-cookie-httponly-false - CSRF cookie must be readable by JS
        secure=settings.ENVIRONMENT == "production",
        samesite=get_samesite_policy(),  # 'lax' for OAuth compatibility
        max_age=settings.JWT_EXPIRY_HOURS * 3600,
        path="/",
        domain="localhost" if settings.ENVIRONMENT != "production" else None,  # Allow cross-port in dev
    )

    return TokenResponse(
        access_token=access_token,
        user=UserResponse(
            id=str(user.id),
            email=user.email,
            name=user.name,
            plan=user.plan.value,
            avatar_url=user.avatar_url,
            created_at=str(user.created_at) if user.created_at else None,
            is_verified=user.is_verified,
        ),
    )


@router.post("/logout")
async def logout(
    response: Response,
    access_token: Optional[str] = Cookie(None),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
):
    """
    Logout user by clearing cookies and blacklisting token.

    Security: Token is added to Redis blacklist to prevent reuse after logout.
    """
    # Get token from cookie or header
    token = access_token or (credentials.credentials if credentials else None)

    if token:
        # ✅ SECURITY FIX: Blacklist the token
        payload = decode_token(token)
        if payload and payload.get("exp"):
            exp_timestamp = payload["exp"]
            expires_at = datetime.fromtimestamp(exp_timestamp, tz=timezone.utc)
            blacklist_token(token, expires_at)

    # Must match the domain used when setting cookies
    domain = "localhost" if settings.ENVIRONMENT != "production" else None
    response.delete_cookie(key="access_token", path="/", domain=domain)
    response.delete_cookie(key="csrf_token", path="/", domain=domain)
    return {"message": "Logged out successfully"}


@router.post("/logout-all")
async def logout_all(
    response: Response,
    current_user: User = Depends(get_current_user),
):
    """
    Revoke all active sessions for the current user.
    """
    revoke_all_user_tokens(str(current_user.id), datetime.now(timezone.utc))
    domain = "localhost" if settings.ENVIRONMENT != "production" else None
    response.delete_cookie(key="access_token", path="/", domain=domain)
    response.delete_cookie(key="csrf_token", path="/", domain=domain)
    return {"message": "Logged out on all devices"}


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)):
    """Get current authenticated user info."""
    return UserResponse(
        id=str(current_user.id),
        email=current_user.email,
        name=current_user.name,
        plan=current_user.plan.value,
        avatar_url=current_user.avatar_url,
        created_at=str(current_user.created_at) if current_user.created_at else None,
        is_verified=current_user.is_verified,
    )


class ProfileUpdate(BaseModel):
    name: Optional[str] = None
    avatar_url: Optional[str] = None


@router.put("/profile", response_model=UserResponse)
async def update_profile(
    profile_data: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update current user's profile."""
    if profile_data.name is not None:
        current_user.name = profile_data.name
    if profile_data.avatar_url is not None:
        current_user.avatar_url = profile_data.avatar_url

    db.commit()
    db.refresh(current_user)

    return UserResponse(
        id=str(current_user.id),
        email=current_user.email,
        name=current_user.name,
        plan=current_user.plan.value,
        avatar_url=current_user.avatar_url,
        created_at=str(current_user.created_at) if current_user.created_at else None,
        is_verified=current_user.is_verified,
    )


@router.get("/stats", response_model=ProfileStatsResponse)
async def get_profile_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get aggregate account stats."""
    from app.models.document import Document
    from app.models.vault import Vault
    from app.models.vault_member import VaultMember

    documents = db.query(Document).filter(Document.user_id == current_user.id).all()
    total_words = sum(document.word_count or 0 for document in documents)
    total_bytes = sum(len((document.raw_text or "").encode("utf-8")) for document in documents)

    return ProfileStatsResponse(
        total_vaults=(
            db.query(func.count(Vault.id))
            .filter(Vault.user_id == current_user.id)
            .scalar()
            or 0
        ),
        shared_vaults=(
            db.query(func.count(func.distinct(VaultMember.vault_id)))
            .filter(VaultMember.user_id == current_user.id)
            .scalar()
            or 0
        ),
        total_documents=len(documents),
        total_words=total_words,
        storage_used_mb=round(total_bytes / (1024 * 1024), 2),
    )


@router.post("/verify-token")
async def verify_token(current_user: User = Depends(get_current_user)):
    """Verify if the current token is valid."""
    return {"valid": True, "user_id": str(current_user.id)}


@router.get("/export")
async def export_user_data(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    format: str = "json"
):
    """GDPR Data Export."""
    from app.models.document import Document
    from app.models.chunk import Chunk
    from app.models.tag import Tag, DocumentTag
    from app.models.chat import ChatSession, ChatMessage
    from app.models.annotation import Annotation
    from app.models.vault import Vault

    user_id = str(current_user.id)

    if format.lower() == "json":
        export_data = {
            "meta": {
                "user_id": user_id,
                "email": current_user.email,
                "exported_at": datetime.utcnow().isoformat(),
                "version": "1.0"
            },
            "profile": {
                "id": str(current_user.id),
                "email": current_user.email,
                "name": current_user.name,
                "plan": current_user.plan.value if hasattr(current_user.plan, 'value') else str(current_user.plan),
                "created_at": str(current_user.created_at) if hasattr(current_user, 'created_at') else None,
            },
            "vaults": [],
            "documents": [],
            "tags": [],
            "chat_sessions": [],
            "annotations": [],
        }

        # Export vaults
        vaults = db.query(Vault).filter(Vault.user_id == user_id).all()
        export_data["vaults"] = [
            {"id": str(v.id), "name": v.name, "description": v.description, "created_at": str(v.created_at)}
            for v in vaults
        ]

        # Export documents
        documents = db.query(Document).filter(Document.user_id == user_id).all()
        export_data["documents"] = [
            {
                "id": str(d.id),
                "title": d.title,
                "source_type": d.source_type.value if hasattr(d.source_type, 'value') else str(d.source_type),
                "content": d.raw_text[:1000] if d.raw_text else None,
                "created_at": str(d.created_at)
            }
            for d in documents
        ]

        # Export tags
        tags = db.query(Tag).filter(Tag.user_id == user_id).all()
        export_data["tags"] = [
            {"id": str(t.id), "name": t.name, "created_at": str(t.created_at)}
            for t in tags
        ]

        return export_data

    elif format.lower() == "csv":
        # SECURITY: Use csv module with proper escaping to prevent CSV Formula Injection.
        # Cells starting with =, +, -, @, TAB, CR, | are prefixed with single quote
        # to prevent Excel/Sheets from interpreting them as formulas.
        import csv as csv_module
        import io

        def sanitize_csv_cell(value: str) -> str:
            """
            Sanitize cell value to prevent CSV formula injection.

            Security: Prefix ANY cell starting with dangerous characters,
            including handling multi-line content.
            """
            if not value:
                return ""

            value = str(value)

            # Remove null bytes
            value = value.replace('\x00', '')

            # Split by newlines and check each line
            lines = value.split('\n')
            sanitized_lines = []

            for line in lines:
                # Check if line starts with formula characters
                if line and line[0] in ('=', '+', '-', '@', '\t', '\r', '|'):
                    line = "'" + line  # Prefix with single quote
                sanitized_lines.append(line)

            # Rejoin with newlines
            return '\n'.join(sanitized_lines)

        documents = db.query(Document).filter(Document.user_id == user_id).all()
        output = io.StringIO()
        writer = csv_module.writer(output, quoting=csv_module.QUOTE_ALL, lineterminator='\n')
        writer.writerow(["ID", "Title", "Source Type", "Created At"])
        for d in documents:
            title = sanitize_csv_cell(d.title) if d.title else ""
            source = sanitize_csv_cell(str(d.source_type.value if hasattr(d.source_type, 'value') else d.source_type))
            writer.writerow([str(d.id), title, source, str(d.created_at) if d.created_at else ""])
        csv_content = output.getvalue()
        return {
            "format": "csv",
            "content": csv_content,
            "content_type": "text/csv",
            "filename": f"neuravault-export-{datetime.utcnow().date()}.csv",
        }

    else:
        raise HTTPException(status_code=400, detail="Format must be 'json' or 'csv'")


@router.delete("/account")
async def delete_account(
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    confirm_email: str = Body(..., embed=True),
):
    """
    GDPR Account Deletion - Delete all user data.
    Requires email confirmation to prevent accidental deletion.
    """
    if confirm_email != current_user.email:
        raise HTTPException(status_code=400, detail="Email confirmation does not match")

    user_id = current_user.id

    # Delete all user data (cascading relationships should handle this)
    db.delete(current_user)
    db.commit()

    revoke_all_user_tokens(str(user_id), datetime.now(timezone.utc))
    domain = "localhost" if settings.ENVIRONMENT != "production" else None
    response.delete_cookie(key="access_token", path="/", domain=domain)
    response.delete_cookie(key="csrf_token", path="/", domain=domain)

    return {"message": "Account deleted successfully", "user_id": str(user_id)}


@router.post("/refresh-csrf")
async def refresh_csrf(response: Response):
    """
    Refresh CSRF token for security.
    """
    csrf_token = create_csrf_token()
    response.set_cookie(
        key="csrf_token",
        value=csrf_token,
        httponly=False,  # nosemgrep: python.fastapi.web.fastapi-cookie-httponly-false.fastapi-cookie-httponly-false - CSRF cookie must be readable by JS
        secure=settings.ENVIRONMENT == "production",
        samesite=get_samesite_policy(),  # 'lax' for OAuth compatibility
        max_age=settings.JWT_EXPIRY_HOURS * 3600,
        path="/",
        domain="localhost" if settings.ENVIRONMENT != "production" else None,  # Allow cross-port in dev
    )
    return {"csrf_token": csrf_token}


@router.post("/forgot-password")
@rate_limit_password_reset
async def forgot_password(
    email: str = Body(..., embed=True),
    db: Session = Depends(get_db),
    request: Request = None,
):
    """
    Request a password reset email.

    Security: Always returns success to prevent email enumeration.
    """
    from app.services.password_reset import PasswordResetService
    from app.core.errors import ErrorCode

    # Validate email format
    try:
        from pydantic import EmailStr, ValidationError
        EmailStr._validate(email)
    except:
        # Return success even for invalid email (prevent enumeration)
        return {
            "message": "If an account exists with this email, a password reset link has been sent.",
            "error_code": None
        }

    reset_service = PasswordResetService(db)
    token = reset_service.generate_reset_token(email)

    if token:
        # Send reset email
        reset_service.send_reset_email(email, token)

    # Always return success (prevent email enumeration)
    return {
        "message": "If an account exists with this email, a password reset link has been sent.",
        "error_code": None
    }


@router.post("/reset-password")
@rate_limit_password_reset
async def reset_password(
    token: str = Body(...),
    new_password: str = Body(..., min_length=8, max_length=128),
    db: Session = Depends(get_db),
    request: Request = None,
):
    """
    Reset password using a valid reset token.
    """
    from app.services.password_reset import PasswordResetService
    from app.core.errors import APIError, ErrorCode

    # Validate password strength
    try:
        UserCreate(email="test@example.com", password=new_password)
    except ValueError as e:
        raise APIError(
            status_code=400,
            error_code=ErrorCode.AUTH_WEAK_PASSWORD,
            message=str(e)
        )

    reset_service = PasswordResetService(db)

    try:
        success = reset_service.reset_password(token, new_password)

        if success:
            return {
                "message": "Password has been reset successfully. You can now log in with your new password.",
                "error_code": None
            }
    except HTTPException as e:
        if "Invalid or expired" in str(e.detail):
            raise APIError(
                status_code=400,
                error_code=ErrorCode.AUTH_RESET_TOKEN_INVALID,
                message="Invalid or expired reset token. Please request a new password reset."
            )
        raise

    raise APIError(
        status_code=500,
        error_code=ErrorCode.INTERNAL_ERROR,
        message="Failed to reset password"
    )


@router.post("/verify-reset-token")
async def verify_reset_token(
    token: str = Body(..., embed=True),
    db: Session = Depends(get_db),
):
    """
    Verify if a password reset token is valid.
    Used by frontend to check token before showing reset form.
    """
    from app.services.password_reset import PasswordResetService
    from app.core.errors import APIError, ErrorCode

    reset_service = PasswordResetService(db)
    user = reset_service.verify_reset_token(token)

    if user:
        return {
            "valid": True,
            "email": user.email,
            "error_code": None
        }

    raise APIError(
        status_code=400,
        error_code=ErrorCode.AUTH_RESET_TOKEN_INVALID,
        message="Invalid or expired reset token"
    )
