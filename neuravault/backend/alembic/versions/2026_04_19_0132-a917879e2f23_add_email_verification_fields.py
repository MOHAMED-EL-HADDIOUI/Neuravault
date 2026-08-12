"""add_email_verification_fields

Revision ID: a917879e2f23
Revises: 32ac8704b03e
Create Date: 2026-04-19 01:32:10.747230+00:00

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "a917879e2f23"
down_revision: Union[str, None] = "32ac8704b03e"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add email verification fields to users table
    op.add_column('users', sa.Column('email_verification_token', sa.String(length=255), nullable=True))
    op.add_column('users', sa.Column('email_verification_token_expires', sa.DateTime(), nullable=True))
    op.add_column('users', sa.Column('email_verified_at', sa.DateTime(), nullable=True))

    # Add index for email verification token lookups
    op.create_index('idx_users_email_verification_token', 'users', ['email_verification_token'], unique=False)


def downgrade() -> None:
    # Remove email verification fields
    op.drop_index('idx_users_email_verification_token', table_name='users')
    op.drop_column('users', 'email_verified_at')
    op.drop_column('users', 'email_verification_token_expires')
    op.drop_column('users', 'email_verification_token')
