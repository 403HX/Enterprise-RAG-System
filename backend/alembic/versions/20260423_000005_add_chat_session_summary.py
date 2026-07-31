"""add chat session summary

Revision ID: 20260423_000005
Revises: 20260423_000004
Create Date: 2026-04-23 00:00:05
"""

from alembic import op
import sqlalchemy as sa


revision = "20260423_000005"
down_revision = "20260423_000004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("chat_sessions", sa.Column("summary", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("chat_sessions", "summary")
