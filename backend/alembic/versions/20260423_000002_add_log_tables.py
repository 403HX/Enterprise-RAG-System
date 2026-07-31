"""add log tables

Revision ID: 20260423_000002
Revises: 20260422_000001
Create Date: 2026-04-23 00:00:02
"""

from alembic import op
import sqlalchemy as sa


revision = "20260423_000002"
down_revision = "20260422_000001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "retrieval_logs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("session_id", sa.Integer(), nullable=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("kb_id", sa.Integer(), nullable=False),
        sa.Column("query_text", sa.Text(), nullable=False),
        sa.Column("vector_hits", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("keyword_hits", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("final_hits", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("latency_ms", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["kb_id"], ["knowledge_bases.id"]),
        sa.ForeignKeyConstraint(["session_id"], ["chat_sessions.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_retrieval_logs_kb_id"), "retrieval_logs", ["kb_id"], unique=False)
    op.create_index(op.f("ix_retrieval_logs_session_id"), "retrieval_logs", ["session_id"], unique=False)
    op.create_index(op.f("ix_retrieval_logs_user_id"), "retrieval_logs", ["user_id"], unique=False)

    op.create_table(
        "generation_logs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("session_id", sa.Integer(), nullable=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("kb_id", sa.Integer(), nullable=False),
        sa.Column("question_text", sa.Text(), nullable=False),
        sa.Column("answer_text", sa.Text(), nullable=True),
        sa.Column("model_name", sa.String(length=128), nullable=False),
        sa.Column("latency_ms", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="success"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["kb_id"], ["knowledge_bases.id"]),
        sa.ForeignKeyConstraint(["session_id"], ["chat_sessions.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_generation_logs_kb_id"), "generation_logs", ["kb_id"], unique=False)
    op.create_index(op.f("ix_generation_logs_session_id"), "generation_logs", ["session_id"], unique=False)
    op.create_index(op.f("ix_generation_logs_user_id"), "generation_logs", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_generation_logs_user_id"), table_name="generation_logs")
    op.drop_index(op.f("ix_generation_logs_session_id"), table_name="generation_logs")
    op.drop_index(op.f("ix_generation_logs_kb_id"), table_name="generation_logs")
    op.drop_table("generation_logs")
    op.drop_index(op.f("ix_retrieval_logs_user_id"), table_name="retrieval_logs")
    op.drop_index(op.f("ix_retrieval_logs_session_id"), table_name="retrieval_logs")
    op.drop_index(op.f("ix_retrieval_logs_kb_id"), table_name="retrieval_logs")
    op.drop_table("retrieval_logs")
