"""
Alembic migration: Add soft deletes and audit trail

Revision ID: add_soft_deletes_audit
Revises: previous_migration
Create Date: 2026-04-18
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = 'add_soft_deletes_audit'
down_revision = None  # Update this to your latest migration
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add deleted_at column to critical tables for soft deletes
    op.add_column('documents', sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('vaults', sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('chunks', sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('tags', sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True))

    # Add indexes for soft delete queries
    op.create_index('ix_documents_deleted_at', 'documents', ['deleted_at'])
    op.create_index('ix_vaults_deleted_at', 'vaults', ['deleted_at'])
    op.create_index('ix_chunks_deleted_at', 'chunks', ['deleted_at'])
    op.create_index('ix_tags_deleted_at', 'tags', ['deleted_at'])

    # Create audit_log table
    op.create_table(
        'audit_log',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('action', sa.String(50), nullable=False),
        sa.Column('entity_type', sa.String(50), nullable=False),
        sa.Column('entity_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('changes', postgresql.JSONB, nullable=True),
        sa.Column('ip_address', sa.String(45), nullable=True),
        sa.Column('user_agent', sa.String(500), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    )

    # Add indexes for audit log queries
    op.create_index('ix_audit_log_user_id', 'audit_log', ['user_id'])
    op.create_index('ix_audit_log_entity_type', 'audit_log', ['entity_type'])
    op.create_index('ix_audit_log_entity_id', 'audit_log', ['entity_id'])
    op.create_index('ix_audit_log_created_at', 'audit_log', ['created_at'])
    op.create_index('ix_audit_log_action', 'audit_log', ['action'])

    # Add foreign key for user_id
    op.create_foreign_key(
        'fk_audit_log_user_id',
        'audit_log', 'users',
        ['user_id'], ['id'],
        ondelete='SET NULL'
    )


def downgrade() -> None:
    # Drop audit log table
    op.drop_table('audit_log')

    # Drop soft delete indexes
    op.drop_index('ix_documents_deleted_at', 'documents')
    op.drop_index('ix_vaults_deleted_at', 'vaults')
    op.drop_index('ix_chunks_deleted_at', 'chunks')
    op.drop_index('ix_tags_deleted_at', 'tags')

    # Drop soft delete columns
    op.drop_column('documents', 'deleted_at')
    op.drop_column('vaults', 'deleted_at')
    op.drop_column('chunks', 'deleted_at')
    op.drop_column('tags', 'deleted_at')
