"""Query-performance indexes for scoped lists and audits."""
from alembic import op
import sqlalchemy as sa

revision = "008"
down_revision = "007"


def upgrade():
    op.create_index(
        "ix_tickets_status_priority_created",
        "tickets",
        ["status", "priority", "created_at"],
    )
    op.create_index(
        "ix_tickets_reporter_created",
        "tickets",
        ["created_by", "created_at"],
    )
    op.create_index(
        "ix_tickets_asset_status",
        "tickets",
        ["asset_id", "status"],
    )
    op.create_index(
        "ix_custody_employee_active",
        "asset_assignments",
        ["employee_id", "returned_at"],
        postgresql_where=sa.text("returned_at IS NULL"),
    )
    op.create_index(
        "ix_asset_requests_employee_status",
        "asset_requests",
        ["employee_id", "status"],
    )
    op.create_index(
        "ix_audit_actor_created",
        "activity_logs",
        ["actor_id", "created_at"],
    )


def downgrade():
    op.drop_index("ix_audit_actor_created", table_name="activity_logs")
    op.drop_index("ix_asset_requests_employee_status", table_name="asset_requests")
    op.drop_index("ix_custody_employee_active", table_name="asset_assignments")
    op.drop_index("ix_tickets_asset_status", table_name="tickets")
    op.drop_index("ix_tickets_reporter_created", table_name="tickets")
    op.drop_index("ix_tickets_status_priority_created", table_name="tickets")