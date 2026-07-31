"""add document retry metadata

Revision ID: 20260425_000009
Revises: 20260425_000008
Create Date: 2026-04-25 00:00:09
"""

from alembic import op
import sqlalchemy as sa


revision = "20260425_000009"
down_revision = "20260425_000008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("documents", sa.Column("retry_count", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("documents", sa.Column("task_source", sa.String(length=32), nullable=True))


def downgrade() -> None:
    op.drop_column("documents", "task_source")
    op.drop_column("documents", "retry_count")
