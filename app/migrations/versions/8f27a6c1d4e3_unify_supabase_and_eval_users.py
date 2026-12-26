"""Unify Supabase and evaluation users.

Revision ID: 8f27a6c1d4e3
Revises: bc3121d6f396
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "8f27a6c1d4e3"
down_revision: Union[str, Sequence[str], None] = "bc3121d6f396"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        "users",
        "email",
        existing_type=sa.String(length=255),
        nullable=True
    )
    op.drop_column("users", "password_hash")
    op.add_column(
        "users",
        sa.Column(
            "auth_provider",
            sa.String(length=20),
            server_default="supabase",
            nullable=False
        )
    )


def downgrade() -> None:
    op.drop_column("users", "auth_provider")
    op.add_column(
        "users",
        sa.Column("password_hash", sa.String(length=255), nullable=True)
    )
    op.execute(
        "UPDATE users "
        "SET email = 'evaluation+' || id::text || '@invalid.local' "
        "WHERE email IS NULL"
    )
    op.alter_column(
        "users",
        "email",
        existing_type=sa.String(length=255),
        nullable=False
    )
