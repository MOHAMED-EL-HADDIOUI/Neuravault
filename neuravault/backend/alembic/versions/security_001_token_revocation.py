"""Add token revocation fields to user model

Revision ID: security_001_token_revocation
Revises: (previous_revision_id)
Create Date: 2026-04-19

SECURITY FIX: Adds fields to support server-side token revocation
- last_password_change: Track when password was changed to invalidate old tokens
- revoked_tokens: JSON array of revoked token JTIs (deprecated, using Redis instead)
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'security_001_token_revocation'
down_revision = None  # Replace with your latest migration ID
branch_labels = None
depends_on = None


def upgrade():
    """Add token revocation support fields."""
    # Add last_password_change column
    op.add_column('users', sa.Column(
        'last_password_change',
        sa.DateTime(),
        nullable=True,
        comment='Timestamp of last password change - used to invalidate old tokens'
    ))

    # Add index for performance
    op.create_index(
        'ix_users_last_password_change',
        'users',
        ['last_password_change'],
        unique=False
    )

    # Note: We're using Redis for token blacklist instead of database
    # This column is kept for backward compatibility but not actively used
    op.add_column('users', sa.Column(
        'revoked_tokens',
        postgresql.JSON(astext_type=sa.Text()),
        nullable=True,
        comment='Deprecated: Token revocation now handled by Redis'
    ))


def downgrade():
    """Remove token revocation support fields."""
    op.drop_index('ix_users_last_password_change', table_name='users')
    op.drop_column('users', 'last_password_change')
    op.drop_column('users', 'revoked_tokens')
