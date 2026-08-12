"""add_content_hash_for_duplicate_detection

Revision ID: ee910c3871f3
Revises: a917879e2f23
Create Date: 2026-04-19 01:43:02.468805+00:00

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "ee910c3871f3"
down_revision: Union[str, None] = "a917879e2f23"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add content_hash field for duplicate detection
    op.add_column(
        "documents", sa.Column("content_hash", sa.String(length=64), nullable=True)
    )

    # Add index for fast duplicate lookups
    op.create_index(
        "idx_documents_content_hash", "documents", ["content_hash"], unique=False
    )

    # Add composite index for vault + content_hash lookups
    op.create_index(
        "idx_documents_vault_content_hash",
        "documents",
        ["vault_id", "content_hash"],
        unique=False,
    )


def downgrade() -> None:
    # Remove indexes
    op.drop_index("idx_documents_vault_content_hash", table_name="documents")
    op.drop_index("idx_documents_content_hash", table_name="documents")

    # Remove column
    op.drop_column("documents", "content_hash")
