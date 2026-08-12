"""merge_migration_heads

Revision ID: ddc37de54852
Revises: 38dd2825eb12, add_soft_deletes_audit
Create Date: 2026-04-19 01:26:48.118992+00:00

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "ddc37de54852"
down_revision: Union[str, None] = ("38dd2825eb12", "add_soft_deletes_audit")
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
