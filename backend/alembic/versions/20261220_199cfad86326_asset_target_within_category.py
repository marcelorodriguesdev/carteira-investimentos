"""asset target within category

Revision ID: 199cfad86326
Revises: f01c4a9063f8
"""

import sqlalchemy as sa
from alembic import op

import app.types


revision = '199cfad86326'
down_revision = 'f01c4a9063f8'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # A plain ADD COLUMN: recreating the table would cascade-delete the tables that depend on it.
    op.add_column("assets", sa.Column("category_target", app.types.ExactDecimal(precision=5, scale=2), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("assets") as batch_op:
        batch_op.drop_column("category_target")
