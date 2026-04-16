"""fix_embedding_index

Revision ID: 38dd2825eb12
Revises: 002
Create Date: 2026-03-21 15:32:05.871333+00:00

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "38dd2825eb12"
down_revision: Union[str, None] = "002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Drop the existing btree index on embedding column
    op.drop_index("ix_chunks_embedding", table_name="chunks", if_exists=True)

    # Create a proper pgvector HNSW index for cosine similarity search
    # Using HNSW (Hierarchical Navigable Small World) which is better for high-dimensional vectors
    op.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_chunks_embedding_hnsw
        ON chunks
        USING hnsw (embedding vector_cosine_ops)
        WITH (m = 16, ef_construction = 64);
        """
    )

    # Also create an IVFFlat index as fallback for compatibility
    op.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_chunks_embedding_ivfflat
        ON chunks
        USING ivfflat (embedding vector_cosine_ops)
        WITH (lists = 100);
        """
    )


def downgrade() -> None:
    # Drop the pgvector indexes
    op.execute("DROP INDEX IF EXISTS idx_chunks_embedding_hnsw;")
    op.execute("DROP INDEX IF EXISTS idx_chunks_embedding_ivfflat;")

    # Recreate the btree index (though it won't work well for vectors)
    op.create_index("ix_chunks_embedding", "chunks", ["embedding"])
