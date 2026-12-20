"""asset applied date

Revision ID: 52dfc02b748e
Revises: 199cfad86326
"""

import sqlalchemy as sa
from alembic import op

import app.types


revision = '52dfc02b748e'
down_revision = '199cfad86326'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # A plain ADD COLUMN: recreating the table would cascade-delete the tables that depend on it.
    op.add_column("assets", sa.Column("applied_at", sa.Date(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("assets") as batch_op:
        batch_op.drop_column("applied_at")
