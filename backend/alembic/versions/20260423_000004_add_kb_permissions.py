"""add kb permissions

Revision ID: 20260423_000004
Revises: 20260423_000003
Create Date: 2026-04-23 00:00:04
"""

from alembic import op
import sqlalchemy as sa


revision = "20260423_000004"
down_revision = "20260423_000003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "kb_permissions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("kb_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("can_read", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("can_write", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["kb_id"], ["knowledge_bases.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("kb_id", "user_id", name="uq_kb_user"),
    )
    op.create_index(op.f("ix_kb_permissions_kb_id"), "kb_permissions", ["kb_id"], unique=False)
    op.create_index(op.f("ix_kb_permissions_user_id"), "kb_permissions", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_kb_permissions_user_id"), table_name="kb_permissions")
    op.drop_index(op.f("ix_kb_permissions_kb_id"), table_name="kb_permissions")
    op.drop_table("kb_permissions")
