"""Encrypt user Gmail and TOTP secrets at rest.

Revision ID: c1f4e2a7b9d0
Revises: 4409be89dda6
Create Date: 2026-04-24 10:35:00.000000
"""

from typing import Sequence, Union

import base64
import hashlib
import json
import os

from alembic import op
import sqlalchemy as sa
from cryptography.fernet import Fernet
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = "c1f4e2a7b9d0"
down_revision: Union[str, None] = "4409be89dda6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _derive_fernet_key(secret: str) -> bytes:
    candidate = (secret or "").strip()
    if not candidate:
        raise RuntimeError(
            "DATA_ENCRYPTION_KEY or JWT_SECRET must be set during migration to encrypt stored secrets."
        )

    try:
        decoded = base64.urlsafe_b64decode(candidate.encode("utf-8"))
        if len(decoded) == 32:
            return candidate.encode("utf-8")
    except Exception:
        pass

    return base64.urlsafe_b64encode(hashlib.sha256(candidate.encode("utf-8")).digest())


def _get_cipher() -> Fernet:
    return Fernet(
        _derive_fernet_key(os.getenv("DATA_ENCRYPTION_KEY") or os.getenv("JWT_SECRET") or "")
    )


def _encrypt_json(cipher: Fernet, value):
    if value is None:
        return None
    payload = json.dumps(value, separators=(",", ":"), sort_keys=True).encode("utf-8")
    return cipher.encrypt(payload).decode("utf-8")


def _encrypt_text(cipher: Fernet, value):
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    return cipher.encrypt(text.encode("utf-8")).decode("utf-8")


def _decrypt_json(cipher: Fernet, value):
    if not value:
        return None
    return json.loads(cipher.decrypt(value.encode("utf-8")).decode("utf-8"))


def _decrypt_text(cipher: Fernet, value):
    if not value:
        return None
    return cipher.decrypt(value.encode("utf-8")).decode("utf-8")


def upgrade() -> None:
    op.add_column("users", sa.Column("gmail_credentials_encrypted", sa.Text(), nullable=True))
    op.add_column("users", sa.Column("gmail_token_encrypted", sa.Text(), nullable=True))
    op.add_column("users", sa.Column("totp_secret_encrypted", sa.Text(), nullable=True))

    connection = op.get_bind()
    cipher = _get_cipher()

    users_table = sa.table(
        "users",
        sa.column("id", postgresql.UUID(as_uuid=True)),
        sa.column("gmail_credentials", sa.JSON()),
        sa.column("gmail_token", sa.JSON()),
        sa.column("totp_secret", sa.String()),
        sa.column("gmail_credentials_encrypted", sa.Text()),
        sa.column("gmail_token_encrypted", sa.Text()),
        sa.column("totp_secret_encrypted", sa.Text()),
    )

    rows = connection.execute(
        sa.select(
            users_table.c.id,
            users_table.c.gmail_credentials,
            users_table.c.gmail_token,
            users_table.c.totp_secret,
        )
    ).mappings()

    for row in rows:
        values = {}
        if row["gmail_credentials"] is not None:
            values["gmail_credentials_encrypted"] = _encrypt_json(
                cipher, row["gmail_credentials"]
            )
        if row["gmail_token"] is not None:
            values["gmail_token_encrypted"] = _encrypt_json(cipher, row["gmail_token"])
        if row["totp_secret"] is not None:
            values["totp_secret_encrypted"] = _encrypt_text(cipher, row["totp_secret"])

        if values:
            connection.execute(
                users_table.update().where(users_table.c.id == row["id"]).values(**values)
            )

    op.drop_column("users", "gmail_credentials")
    op.drop_column("users", "gmail_token")
    op.drop_column("users", "totp_secret")


def downgrade() -> None:
    op.add_column("users", sa.Column("gmail_credentials", sa.JSON(), nullable=True))
    op.add_column("users", sa.Column("gmail_token", sa.JSON(), nullable=True))
    op.add_column("users", sa.Column("totp_secret", sa.String(), nullable=True))

    connection = op.get_bind()
    cipher = _get_cipher()

    users_table = sa.table(
        "users",
        sa.column("id", postgresql.UUID(as_uuid=True)),
        sa.column("gmail_credentials", sa.JSON()),
        sa.column("gmail_token", sa.JSON()),
        sa.column("totp_secret", sa.String()),
        sa.column("gmail_credentials_encrypted", sa.Text()),
        sa.column("gmail_token_encrypted", sa.Text()),
        sa.column("totp_secret_encrypted", sa.Text()),
    )

    rows = connection.execute(
        sa.select(
            users_table.c.id,
            users_table.c.gmail_credentials_encrypted,
            users_table.c.gmail_token_encrypted,
            users_table.c.totp_secret_encrypted,
        )
    ).mappings()

    for row in rows:
        values = {}
        if row["gmail_credentials_encrypted"] is not None:
            values["gmail_credentials"] = _decrypt_json(
                cipher, row["gmail_credentials_encrypted"]
            )
        if row["gmail_token_encrypted"] is not None:
            values["gmail_token"] = _decrypt_json(cipher, row["gmail_token_encrypted"])
        if row["totp_secret_encrypted"] is not None:
            values["totp_secret"] = _decrypt_text(cipher, row["totp_secret_encrypted"])

        if values:
            connection.execute(
                users_table.update().where(users_table.c.id == row["id"]).values(**values)
            )

    op.drop_column("users", "gmail_credentials_encrypted")
    op.drop_column("users", "gmail_token_encrypted")
    op.drop_column("users", "totp_secret_encrypted")
