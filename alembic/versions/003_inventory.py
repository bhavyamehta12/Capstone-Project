"""Create frozen historical tables for assets and asset_assignments."""

import sqlalchemy as sa
from alembic import op

revision = "003"
down_revision = "002"


def upgrade():
    op.create_table(
        "assets",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("tag", sa.String(), nullable=False, unique=True),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("brand", sa.String(), nullable=False),
        sa.Column("model", sa.String(), nullable=False),
        sa.Column("serial", sa.String(), nullable=False, unique=True),
        sa.Column("purchased", sa.Date(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.CheckConstraint(
            "status IN ('AVAILABLE','ASSIGNED','UNDER_REPAIR','LOST','RETIRED')",
            name="assets_status_check",
        ),
        sa.CheckConstraint(
            "kind IN ('Laptop','Monitor','Keyboard','Mouse','Printer')",
            name="assets_kind_check",
        ),
    )
    op.create_index("inventory_state", "assets", ["status", "kind"])
    op.create_table(
        "asset_assignments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("asset_id", sa.Integer(), sa.ForeignKey("assets.id"), nullable=False),
        sa.Column("employee_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("assigned_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column(
            "assigned_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("returned_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("returned_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.CheckConstraint(
            "returned_at IS NULL OR returned_at >= assigned_at", name="custody_dates_check"
        ),
    )
    op.create_index("ix_asset_assignments_asset_id", "asset_assignments", ["asset_id"])
    op.create_index("ix_asset_assignments_employee_id", "asset_assignments", ["employee_id"])
    op.create_index("ix_asset_assignments_assigned_by", "asset_assignments", ["assigned_by"])
    op.create_index("ix_asset_assignments_returned_by", "asset_assignments", ["returned_by"])
    op.create_index(
        "one_active",
        "asset_assignments",
        ["asset_id"],
        unique=True,
        postgresql_where=sa.text("returned_at IS NULL"),
    )


def downgrade():
    op.drop_table("asset_assignments")
    op.drop_table("assets")
