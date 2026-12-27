"""Expand profiles and add addresses and favorites.

Revision ID: a91c2f7d4e60
Revises: 8f27a6c1d4e3
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "a91c2f7d4e60"
down_revision: Union[str, Sequence[str], None] = "8f27a6c1d4e3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        "dishes",
        "is_available",
        existing_type=sa.Boolean(),
        existing_nullable=False,
        server_default=sa.text("true"),
    )
    op.create_check_constraint(
        "ck_carts_version_positive",
        "carts",
        "version > 0",
    )
    op.create_check_constraint(
        "ck_dishes_spice_level",
        "dishes",
        "spice_level BETWEEN 0 AND 5",
    )
    op.create_check_constraint(
        "ck_dishes_veg_type",
        "dishes",
        "veg_type IN ('veg','nonveg','egg')",
    )
    op.create_check_constraint(
        "ck_confirmations_cart_version",
        "confirmations",
        "cart_version > 0",
    )
    op.create_check_constraint(
        "ck_confirmations_total",
        "confirmations",
        "total >= 0",
    )
    op.create_check_constraint(
        "ck_order_items_unit_price",
        "order_items",
        "unit_price >= 0",
    )
    op.create_check_constraint(
        "ck_order_items_quantity",
        "order_items",
        "quantity > 0",
    )
    op.create_check_constraint(
        "ck_order_events_status",
        "order_events",
        "status IN ('PLACED','ACCEPTED','PREPARING',"
        "'OUT_FOR_DELIVERY','DELIVERED','CANCELLED')",
    )
    op.alter_column(
        "profiles",
        "user_id",
        new_column_name="id",
        existing_type=postgresql.UUID(as_uuid=True),
        nullable=False,
    )
    op.add_column(
        "profiles",
        sa.Column(
            "full_name",
            sa.String(length=100),
            server_default="User",
            nullable=False,
        ),
    )
    op.add_column(
        "profiles",
        sa.Column("phone", sa.String(length=20), nullable=True),
    )
    op.add_column(
        "profiles",
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.add_column(
        "profiles",
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.alter_column(
        "profiles",
        "default_budget",
        existing_type=sa.Integer(),
        type_=sa.Numeric(10, 2),
        existing_nullable=False,
        server_default=sa.text("500.00"),
        postgresql_using="default_budget::numeric / 100",
    )

    op.create_table(
        "addresses",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("label", sa.String(length=50), nullable=False),
        sa.Column("address_line", sa.String(length=500), nullable=False),
        sa.Column("city", sa.String(length=100), nullable=False),
        sa.Column("state", sa.String(length=100), nullable=False),
        sa.Column("postal_code", sa.String(length=20), nullable=False),
        sa.Column(
            "is_default",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_addresses_user_id", "addresses", ["user_id"])

    op.create_table(
        "favorites",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("dish_id", sa.String(length=20), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["dish_id"],
            ["dishes.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "dish_id", name="uq_favorites_user_dish"),
    )


def downgrade() -> None:
    op.drop_constraint("ck_order_events_status", "order_events", type_="check")
    op.drop_constraint("ck_order_items_quantity", "order_items", type_="check")
    op.drop_constraint("ck_order_items_unit_price", "order_items", type_="check")
    op.drop_constraint("ck_confirmations_total", "confirmations", type_="check")
    op.drop_constraint(
        "ck_confirmations_cart_version",
        "confirmations",
        type_="check",
    )
    op.drop_constraint("ck_dishes_veg_type", "dishes", type_="check")
    op.drop_constraint("ck_dishes_spice_level", "dishes", type_="check")
    op.drop_constraint("ck_carts_version_positive", "carts", type_="check")
    op.alter_column(
        "dishes",
        "is_available",
        existing_type=sa.Boolean(),
        existing_nullable=False,
        server_default=None,
    )
    op.drop_table("favorites")
    op.drop_index("ix_addresses_user_id", table_name="addresses")
    op.drop_table("addresses")
    op.alter_column(
        "profiles",
        "default_budget",
        existing_type=sa.Numeric(10, 2),
        type_=sa.Integer(),
        existing_nullable=False,
        server_default=None,
        postgresql_using="round(default_budget * 100)::integer",
    )
    op.drop_column("profiles", "updated_at")
    op.drop_column("profiles", "created_at")
    op.drop_column("profiles", "phone")
    op.drop_column("profiles", "full_name")
    op.alter_column(
        "profiles",
        "id",
        new_column_name="user_id",
        existing_type=postgresql.UUID(as_uuid=True),
        nullable=False,
    )
