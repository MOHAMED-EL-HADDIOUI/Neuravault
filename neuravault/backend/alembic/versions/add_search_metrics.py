"""
Create search_metrics table

Revision ID: add_search_metrics
Revises:
Create Date: 2026-04-19
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'add_search_metrics'
down_revision = None  # Update this with the actual previous revision
branch_labels = None
depends_on = None


def upgrade():
    # Create search_metrics table
    op.create_table(
        'search_metrics',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('vault_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('query', sa.String(500), nullable=False),
        sa.Column('query_length', sa.Integer(), nullable=False),
        sa.Column('total_results', sa.Integer(), nullable=False),
        sa.Column('top_k', sa.Integer(), nullable=False),
        sa.Column('clicked_document_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('clicked_position', sa.Integer(), nullable=True),
        sa.Column('clicked_score', sa.Float(), nullable=True),
        sa.Column('dwell_time_seconds', sa.Integer(), nullable=True),
        sa.Column('had_click', sa.Integer(), default=0),
        sa.Column('clicked_in_top_3', sa.Integer(), default=0),
        sa.Column('clicked_in_top_5', sa.Integer(), default=0),
        sa.Column('meta', postgresql.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['vault_id'], ['vaults.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['clicked_document_id'], ['documents.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )

    # Create indexes for better query performance
    op.create_index('idx_search_metrics_vault_created', 'search_metrics', ['vault_id', 'created_at'])
    op.create_index('idx_search_metrics_user', 'search_metrics', ['user_id'])
    op.create_index('idx_search_metrics_created', 'search_metrics', ['created_at'])


def downgrade():
    # Drop indexes
    op.drop_index('idx_search_metrics_created', table_name='search_metrics')
    op.drop_index('idx_search_metrics_user', table_name='search_metrics')
    op.drop_index('idx_search_metrics_vault_created', table_name='search_metrics')

    # Drop table
    op.drop_table('search_metrics')
