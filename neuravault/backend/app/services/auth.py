from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any
import jwt
from jwt.exceptions import InvalidTokenError as JWTError, ExpiredSignatureError
from passlib.context import CryptContext
import redis
from app.core.config import settings
from app.models.user import User

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
USER_REVOCATION_PREFIX = "blacklist:user:"

# ✅ SECURITY FIX: Initialize Redis client for token blacklist
try:
    redis_client = redis.from_url(
        settings.REDIS_URL,
        password=settings.REDIS_PASSWORD or None,
        decode_responses=True,
    )
except Exception:
    redis_client = None  # Fallback if Redis unavailable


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
    Create a JWT access token with timezone-aware timestamps.

    Security improvements:
    - Uses timezone-aware datetime (Python 3.11+ recommended)
    - Includes 'nbf' (not before) claim to prevent premature token use
    - Includes 'iat' (issued at) for token age tracking
    """
    to_encode = data.copy()

    # Use timezone-aware datetime (fixes deprecation warning)
    now = datetime.now(timezone.utc)

    if expires_delta:
        expire = now + expires_delta
    else:
        expire = now + timedelta(hours=settings.JWT_EXPIRY_HOURS)

    to_encode.update({
        "exp": expire,
        "iat": now,
        "nbf": now,  # Not before - prevents token use before issuance
    })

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
    Decode and validate a JWT token with explicit expiry checking.

    Security:
    - Validates signature
    - Checks expiration explicitly
    - Validates not-before (nbf) claim
    - Logs all failures for security monitoring

    Returns:
        Token payload if valid, None otherwise
    """
    try:
        # Decode with strict validation
        payload = jwt.decode(
            token,
            settings.JWT_SECRET,
            algorithms=[settings.ALGORITHM],
            options={
                "verify_signature": True,
                "verify_exp": True,
                "verify_nbf": True,
                "require_exp": True,
                "require_iat": True,
            }
        )

        # Additional expiry check (defense in depth)
        exp = payload.get("exp")
        if exp:
            exp_datetime = datetime.fromtimestamp(exp, tz=timezone.utc)
            if exp_datetime < datetime.now(timezone.utc):
                import logging
                logger = logging.getLogger(__name__)
                logger.warning(
                    "token_expired_explicit_check",
                    extra={
                        "exp": exp,
                        "now": datetime.now(timezone.utc).timestamp(),
                        "diff_seconds": (datetime.now(timezone.utc) - exp_datetime).total_seconds()
                    }
                )
                return None

        return payload

    except jwt.ExpiredSignatureError:
        import logging
        logger = logging.getLogger(__name__)
        logger.warning("token_validation_failed", extra={"reason": "expired_signature"})
        return None
    except jwt.InvalidTokenError as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.warning("token_validation_failed", extra={"reason": str(type(e).__name__), "detail": str(e)})
        return None
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error("token_decode_unexpected_error", extra={"error": str(e)}, exc_info=True)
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


def blacklist_token(token: str, expires_at: datetime) -> None:
    """
    Add token to blacklist until its expiration.

    Security: Prevents use of stolen tokens after logout.
    Tokens are stored in Redis with TTL matching their expiration.
    """
    if not redis_client:
        import logging
        logging.warning("Redis unavailable for token blacklisting - token revocation degraded")
        return

    try:
        ttl = int((expires_at - datetime.now(timezone.utc)).total_seconds())
        if ttl > 0:
            redis_client.setex(f"blacklist:token:{token}", ttl, "1")
    except Exception as e:
        import logging
        logging.error(f"Failed to blacklist token: {e}")


def is_token_blacklisted(token: str) -> bool:
    """
    Check if token is blacklisted.

    Security: Fails CLOSED - if Redis is unreachable, tokens are rejected
    to prevent use of revoked tokens during outages.
    """
    if not redis_client:
        return True

    try:
        return redis_client.exists(f"blacklist:token:{token}") > 0
    except Exception:
        return True


def revoke_all_user_tokens(user_id: str, issued_before: datetime) -> None:
    """
    Revoke all tokens for a user issued at or before the provided timestamp.
    """
    if not redis_client:
        import logging
        logging.warning("Redis unavailable for user-wide token revocation")
        return

    try:
        redis_client.set(USER_REVOCATION_PREFIX + user_id, int(issued_before.timestamp()))
    except Exception as e:
        import logging
        logging.error(f"Failed to revoke user tokens: {e}")


def is_user_token_revoked(user_id: str, payload: Dict[str, Any]) -> bool:
    """
    Check whether a token predates the user's revocation timestamp.
    """
    if not redis_client or not user_id:
        return False

    try:
        revoked_after = redis_client.get(USER_REVOCATION_PREFIX + user_id)
        if not revoked_after:
            return False

        token_issued_at = int(payload.get("iat") or 0)
        return token_issued_at <= int(revoked_after)
    except Exception:
        return False


class TokenData:
    """Token payload data structure."""

    def __init__(self, user_id: str, email: str, plan: str = "free"):
        self.user_id = user_id
        self.email = email
        self.plan = plan
