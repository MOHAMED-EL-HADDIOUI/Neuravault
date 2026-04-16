"""Add Gmail OAuth fields to users

Revision ID: 002
Revises: 001
Create Date: 2026-03-19 00:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("avatar_url", sa.String(500), nullable=True))
    op.add_column(
        "users", sa.Column("gmail_credentials", postgresql.JSONB, nullable=True)
    )
    op.add_column("users", sa.Column("gmail_token", postgresql.JSONB, nullable=True))
    op.add_column(
        "users",
        sa.Column(
            "gmail_connected", sa.Boolean(), nullable=True, server_default="false"
        ),
    )
    op.alter_column("users", "hashed_password", nullable=True)


def downgrade() -> None:
    op.drop_column("users", "gmail_connected")
    op.drop_column("users", "gmail_token")
    op.drop_column("users", "gmail_credentials")
    op.drop_column("users", "avatar_url")
    op.alter_column("users", "hashed_password", nullable=False)
