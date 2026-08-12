"""
Application-level encryption helpers for secrets stored in the database.
"""

import base64
import hashlib
import json
from functools import lru_cache
from typing import Any, Optional

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import settings


def _derive_fernet_key(secret: str) -> bytes:
    """
    Normalize arbitrary secret material into a Fernet-compatible key.

    If the supplied value already looks like a urlsafe base64 Fernet key, reuse it.
    Otherwise derive a stable 32-byte key via SHA-256.
    """
    candidate = (secret or "").strip()
    if not candidate:
        raise ValueError("Missing encryption secret material")

    try:
        decoded = base64.urlsafe_b64decode(candidate.encode("utf-8"))
        if len(decoded) == 32:
            return candidate.encode("utf-8")
    except Exception:
        pass

    return base64.urlsafe_b64encode(hashlib.sha256(candidate.encode("utf-8")).digest())


@lru_cache(maxsize=1)
def _get_cipher() -> Fernet:
    key_material = settings.DATA_ENCRYPTION_KEY or settings.JWT_SECRET
    return Fernet(_derive_fernet_key(key_material))


def encrypt_text(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None

    text = value.strip()
    if not text:
        return None

    return _get_cipher().encrypt(text.encode("utf-8")).decode("utf-8")


def decrypt_text(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None

    token = value.strip()
    if not token:
        return None

    try:
        return _get_cipher().decrypt(token.encode("utf-8")).decode("utf-8")
    except InvalidToken:
        return None


def encrypt_json(value: Optional[Any]) -> Optional[str]:
    if value is None:
        return None

    return encrypt_text(json.dumps(value, separators=(",", ":"), sort_keys=True))


def decrypt_json(value: Optional[str]) -> Optional[Any]:
    decrypted = decrypt_text(value)
    if decrypted is None:
        return None

    try:
        return json.loads(decrypted)
    except json.JSONDecodeError:
        return None
