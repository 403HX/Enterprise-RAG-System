"""rename legacy vector point id column

Revision ID: 20260423_000006
Revises: 20260423_000005
Create Date: 2026-04-23 00:00:06
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect


revision = "20260423_000006"
down_revision = "20260423_000005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    columns = {column["name"] for column in inspect(op.get_bind()).get_columns("document_chunks")}
    if "qdrant_point_id" in columns and "milvus_point_id" not in columns:
        op.alter_column(
            "document_chunks",
            "qdrant_point_id",
            new_column_name="milvus_point_id",
            existing_type=sa.String(length=128),
            existing_nullable=False,
        )


def downgrade() -> None:
    columns = {column["name"] for column in inspect(op.get_bind()).get_columns("document_chunks")}
    if "milvus_point_id" in columns and "qdrant_point_id" not in columns:
        op.alter_column(
            "document_chunks",
            "milvus_point_id",
            new_column_name="qdrant_point_id",
            existing_type=sa.String(length=128),
            existing_nullable=False,
        )
