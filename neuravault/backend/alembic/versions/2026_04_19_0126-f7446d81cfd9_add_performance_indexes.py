"""add_performance_indexes

Revision ID: f7446d81cfd9
Revises: ddc37de54852
Create Date: 2026-04-19 01:26:58.766997+00:00

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "f7446d81cfd9"
down_revision: Union[str, None] = "ddc37de54852"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add indexes for frequently queried fields
    op.create_index(
        "idx_documents_status", "documents", ["status"], unique=False
    )
    op.create_index(
        "idx_documents_vault_id", "documents", ["vault_id"], unique=False
    )
    op.create_index(
        "idx_chunks_vault_id", "chunks", ["vault_id"], unique=False
    )
    op.create_index(
        "idx_chunks_document_id", "chunks", ["document_id"], unique=False
    )
    op.create_index(
        "idx_users_email", "users", ["email"], unique=True
    )
    op.create_index(
        "idx_chat_messages_session_id", "chat_messages", ["session_id"], unique=False
    )
    op.create_index(
        "idx_vault_members_vault_id", "vault_members", ["vault_id"], unique=False
    )
    op.create_index(
        "idx_vault_members_user_id", "vault_members", ["user_id"], unique=False
    )


def downgrade() -> None:
    # Drop indexes in reverse order
    op.drop_index("idx_vault_members_user_id", table_name="vault_members")
    op.drop_index("idx_vault_members_vault_id", table_name="vault_members")
    op.drop_index("idx_chat_messages_session_id", table_name="chat_messages")
    op.drop_index("idx_users_email", table_name="users")
    op.drop_index("idx_chunks_document_id", table_name="chunks")
    op.drop_index("idx_chunks_vault_id", table_name="chunks")
    op.drop_index("idx_documents_vault_id", table_name="documents")
    op.drop_index("idx_documents_status", table_name="documents")
