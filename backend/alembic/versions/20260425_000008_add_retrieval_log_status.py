"""add retrieval log status

Revision ID: 20260425_000008
Revises: 20260425_000007
Create Date: 2026-04-25 00:00:08
"""

from alembic import op
import sqlalchemy as sa


revision = "20260425_000008"
down_revision = "20260425_000007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "retrieval_logs",
        sa.Column("status", sa.String(length=32), nullable=False, server_default="success"),
    )
    op.add_column(
        "retrieval_logs",
        sa.Column("error_message", sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("retrieval_logs", "error_message")
    op.drop_column("retrieval_logs", "status")
