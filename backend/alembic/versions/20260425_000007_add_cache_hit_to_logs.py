"""add cache hit to logs

Revision ID: 20260425_000007
Revises: 20260423_000006
Create Date: 2026-04-25 00:00:07
"""

from alembic import op
import sqlalchemy as sa


revision = "20260425_000007"
down_revision = "20260423_000006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("retrieval_logs", sa.Column("cache_hit", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("generation_logs", sa.Column("cache_hit", sa.Boolean(), nullable=False, server_default=sa.false()))


def downgrade() -> None:
    op.drop_column("generation_logs", "cache_hit")
    op.drop_column("retrieval_logs", "cache_hit")
