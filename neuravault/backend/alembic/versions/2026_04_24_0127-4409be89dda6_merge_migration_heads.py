"""merge_migration_heads

Revision ID: 4409be89dda6
Revises: ee910c3871f3, add_search_metrics, security_001_token_revocation
Create Date: 2026-04-24 01:27:59.303350+00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '4409be89dda6'
down_revision: Union[str, None] = ('ee910c3871f3', 'add_search_metrics', 'security_001_token_revocation')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
