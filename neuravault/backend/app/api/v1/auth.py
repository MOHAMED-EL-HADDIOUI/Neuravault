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
from pydantic import BaseModel, EmailStr, Field
from uuid import UUID
from typing import Optional, Dict, List, Any
import json
import re
import secrets
from datetime import datetime

from ...core.database import get_db
from ...core.config import settings
from ...models.user import User
from ...services.auth import (
    hash_password,
    verify_password,
    create_access_token,
    get_user_from_token,
)

router = APIRouter(prefix="/auth", tags=["auth"])
security = HTTPBearer(auto_error=False)


# Rate limiting for auth endpoints
import time
from collections import defaultdict
from functools import wraps

_auth_rate_limit_store: dict = defaultdict(list)
_AUTH_RATE_LIMIT = 5 # requests
_AUTH_RATE_WINDOW = 300 # 5 minutes in seconds
_last_cleanup = [0.0]  # Closure-safe mutable container for cleanup timestamp
_CLEANUP_INTERVAL = 60.0  # Run cleanup at most once per 60 seconds


def _cleanup_auth_store() -> None:
    """Remove expired entries from auth rate limit store to prevent memory leak."""
    current_time = time.time()
    if current_time - _last_cleanup[0] < _CLEANUP_INTERVAL:
        return
    _last_cleanup[0] = current_time
    cutoff = current_time - _AUTH_RATE_WINDOW
    expired_keys = [
        k for k, entries in _auth_rate_limit_store.items()
        if all(ts <= cutoff for ts in entries)
    ]
    for k in expired_keys:
        del _auth_rate_limit_store[k]


def rate_limit_auth(func):
    """Rate limiting decorator for auth endpoints."""
    @wraps(func)
    async def wrapper(*args, **kwargs):
        request = kwargs.get("request")
        if request:
            # SECURITY: Use direct client IP for auth rate limiting.
            # Never trust X-Forwarded-For here — auth endpoints must be
            # rate-limited by the actual connecting IP, not upstream headers.
            client_ip = request.client.host if request.client else "unknown"
        else:
            client_ip = "unknown"

        current_time = time.time()

        # SECURITY: Periodic cleanup to prevent unbounded memory growth
        _cleanup_auth_store()

        _auth_rate_limit_store[client_ip] = [
            t for t in _auth_rate_limit_store[client_ip]
            if current_time - t < _AUTH_RATE_WINDOW
        ]

        if len(_auth_rate_limit_store[client_ip]) >= _AUTH_RATE_LIMIT:
            raise HTTPException(
                status_code=429,
                detail="Too many authentication attempts. Please try again later.",
                headers={"Retry-After": str(_AUTH_RATE_WINDOW)}
            )

        _auth_rate_limit_store[client_ip].append(current_time)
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

        user_data = get_user_from_token(token)

        if not user_data:
            raise HTTPException(
                status_code=401,
                detail="Invalid or expired token",
                headers={"WWW-Authenticate": "Bearer"},
            )

        user = db.query(User).filter(User.id == UUID(user_data["user_id"])).first()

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
        samesite="lax",  # 'lax' for better UX, use 'strict' for maximum security
        max_age=settings.JWT_EXPIRY_HOURS * 3600,
        path="/",
    )
    
    # Set CSRF token cookie (not HttpOnly so JS can read it)
    csrf_token = create_csrf_token()
    response.set_cookie(
        key="csrf_token",
        value=csrf_token,
        httponly=False,  # JS needs to read this for CSRF header
        secure=settings.ENVIRONMENT == "production",
        samesite="lax",
        max_age=settings.JWT_EXPIRY_HOURS * 3600,
        path="/",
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

    access_token = create_access_token(
        {"sub": str(user.id), "email": user.email, "plan": user.plan.value}
    )

    # Set HttpOnly cookie
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=settings.ENVIRONMENT == "production",
        samesite="lax",
        max_age=settings.JWT_EXPIRY_HOURS * 3600,
        path="/",
    )
    
    # Set CSRF token
    csrf_token = create_csrf_token()
    response.set_cookie(
        key="csrf_token",
        value=csrf_token,
        httponly=False,
        secure=settings.ENVIRONMENT == "production",
        samesite="lax",
        max_age=settings.JWT_EXPIRY_HOURS * 3600,
        path="/",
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
async def logout(response: Response):
    """
    Logout user by clearing cookies.
    """
    response.delete_cookie(key="access_token", path="/")
    response.delete_cookie(key="csrf_token", path="/")
    return {"message": "Logged out successfully"}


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
    from ...models.document import Document
    from ...models.vault import Vault
    from ...models.vault_member import VaultMember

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
    from ...models.document import Document
    from ...models.chunk import Chunk
    from ...models.tag import Tag, DocumentTag
    from ...models.chat import ChatSession, ChatMessage
    from ...models.annotation import Annotation
    from ...models.vault import Vault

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
    # Cells starting with =, +, -, @, TAB, CR are prefixed with single quote
    # to prevent Excel/Sheets from interpreting them as formulas.
    import csv as csv_module
    import io
    documents = db.query(Document).filter(Document.user_id == user_id).all()
    output = io.StringIO()
    writer = csv_module.writer(output, quoting=csv_module.QUOTE_ALL, lineterminator='
')
    writer.writerow(["ID", "Title", "Source Type", "Created At"])
    for d in documents:
        title = str(d.title) if d.title else ""
        # SECURITY: Prefix formula-like cells to neutralize formula injection
        if title.startswith(('=', '+', '-', '@', '	', '')):
            title = "'" + title
        source = str(d.source_type.value if hasattr(d.source_type, 'value') else d.source_type)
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
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    confirm_email: str = Body(...),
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
        httponly=False,
        secure=settings.ENVIRONMENT == "production",
        samesite="lax",
        max_age=settings.JWT_EXPIRY_HOURS * 3600,
        path="/",
    )
    return {"csrf_token": csrf_token}
