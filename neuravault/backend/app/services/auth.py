from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from jose import jwt, JWTError
from passlib.context import CryptContext
from ..core.config import settings
from ..models.user import User

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain password against a hash."""
    return pwd_context.verify(plain_password, hashed_password)


def hash_password(password: str) -> str:
    """Hash a password for storage."""
    return pwd_context.hash(password)


def create_access_token(
    data: Dict[str, Any], expires_delta: Optional[timedelta] = None
) -> str:
    """
    Create a JWT access token.
    """
    to_encode = data.copy()

    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(hours=settings.JWT_EXPIRY_HOURS)

    to_encode.update({"exp": expire, "iat": datetime.utcnow()})

    encoded_jwt = jwt.encode(
        to_encode, settings.JWT_SECRET, algorithm=settings.ALGORITHM
    )
    return encoded_jwt


def create_signed_state_token(
    subject: str, token_type: str, expires_delta: Optional[timedelta] = None
) -> str:
    """Create a short-lived signed token for OAuth state and similar flows."""
    return create_access_token(
        {"sub": subject, "type": token_type},
        expires_delta=expires_delta or timedelta(minutes=15),
    )


def decode_token(token: str) -> Optional[Dict[str, Any]]:
    """
    Decode and validate a JWT token.
    Returns None if token is invalid or expired.
    """
    try:
        payload = jwt.decode(
            token, settings.JWT_SECRET, algorithms=[settings.ALGORITHM]
        )
        return payload
    except JWTError:
        return None


def get_user_from_token(token: str) -> Optional[Dict[str, Any]]:
    """
    Extract user info from a JWT token.
    """
    payload = decode_token(token)
    if not payload:
        return None

    return {
        "user_id": payload.get("sub"),
        "email": payload.get("email"),
        "plan": payload.get("plan"),
    }


def decode_signed_state_token(
    token: str, expected_type: str
) -> Optional[Dict[str, Any]]:
    """Decode a short-lived signed token and validate its purpose."""
    payload = decode_token(token)
    if not payload or payload.get("type") != expected_type:
        return None
    return payload


class TokenData:
    """Token payload data structure."""

    def __init__(self, user_id: str, email: str, plan: str = "free"):
        self.user_id = user_id
        self.email = email
        self.plan = plan
