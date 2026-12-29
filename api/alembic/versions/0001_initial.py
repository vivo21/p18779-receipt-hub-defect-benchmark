"""初始表结构：users / receipts / attachments。"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=64), nullable=False, unique=True),
        sa.Column(
            "department",
            sa.String(length=64),
            nullable=False,
            server_default="财务部",
        ),
    )
    op.create_table(
        "receipts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(length=32), nullable=False, unique=True),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column(
            "reimburser_id",
            sa.Integer(),
            sa.ForeignKey("users.id"),
            nullable=False,
        ),
        sa.Column(
            "amount_cents", sa.BigInteger(), nullable=False, server_default="0"
        ),
        sa.Column("expense_date", sa.Date(), nullable=False),
        sa.Column(
            "status",
            sa.String(length=16),
            nullable=False,
            server_default="draft",
        ),
        sa.Column("memo", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_receipts_code", "receipts", ["code"], unique=True)
    op.create_index("ix_receipts_expense_date", "receipts", ["expense_date"])
    op.create_index("ix_receipts_status", "receipts", ["status"])
    op.create_index("ix_receipts_reimburser_id", "receipts", ["reimburser_id"])
    op.create_table(
        "attachments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "receipt_id",
            sa.Integer(),
            sa.ForeignKey("receipts.id"),
            nullable=False,
        ),
        sa.Column("filename", sa.String(length=255), nullable=False),
        sa.Column(
            "stored_name", sa.String(length=255), nullable=False, unique=True
        ),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column(
            "content_type",
            sa.String(length=128),
            nullable=False,
            server_default="application/octet-stream",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_attachments_receipt_id", "attachments", ["receipt_id"])


def downgrade() -> None:
    op.drop_index("ix_attachments_receipt_id", table_name="attachments")
    op.drop_table("attachments")
    op.drop_index("ix_receipts_reimburser_id", table_name="receipts")
    op.drop_index("ix_receipts_status", table_name="receipts")
    op.drop_index("ix_receipts_expense_date", table_name="receipts")
    op.drop_index("ix_receipts_code", table_name="receipts")
    op.drop_table("receipts")
    op.drop_table("users")
