"""Create frozen historical tables for tickets and ticket_history."""

import sqlalchemy as sa
from alembic import op

revision = "004"
down_revision = "003"


def upgrade():
    op.create_table(
        "tickets",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(), nullable=False, unique=True),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("description", sa.String(), nullable=False),
        sa.Column("category", sa.String(), nullable=False),
        sa.Column("priority", sa.String(), nullable=False),
        sa.Column("explanation", sa.String(), nullable=False),
        sa.Column("rule", sa.String(), nullable=False),
        sa.Column("hours", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("assigned_to", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("asset_id", sa.Integer(), sa.ForeignKey("assets.id"), nullable=True),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("resolution", sa.String(), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.CheckConstraint(
            "priority IN ('CRITICAL','HIGH','MEDIUM','LOW') AND hours>0",
            name="tickets_priority_check",
        ),
        sa.CheckConstraint(
            "category IN ('Hardware','Software','Network','Access','Other')",
            name="tickets_category_check",
        ),
        sa.CheckConstraint(
            "status IN ('OPEN','ASSIGNED','IN_PROGRESS','RESOLVED','CLOSED')",
            name="tickets_status_check",
        ),
        sa.CheckConstraint(
            "(status='OPEN') = (assigned_to IS NULL)", name="tickets_assigned_check"
        ),
        sa.CheckConstraint(
            "(status IN ('RESOLVED','CLOSED'))=(resolved_at IS NOT NULL) "
            "AND (resolved_at IS NULL)=(resolution IS NULL)",
            name="tickets_resolved_check",
        ),
        sa.CheckConstraint(
            "(status='CLOSED')=(closed_at IS NOT NULL) "
            "AND resolved_at>=created_at AND closed_at>=resolved_at",
            name="tickets_timeline_check",
        ),
    )
    op.create_index("ix_tickets_created_by", "tickets", ["created_by"])
    op.create_index("ix_tickets_assigned_to", "tickets", ["assigned_to"])
    op.create_index("ix_tickets_asset_id", "tickets", ["asset_id"])
    op.create_index("assigned_queue", "tickets", ["assigned_to", "status", "created_at"])
    op.create_table(
        "ticket_history",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("ticket_id", sa.Integer(), sa.ForeignKey("tickets.id"), nullable=False),
        sa.Column("actor_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("message", sa.String(), nullable=False),
        sa.Column("event", sa.String(), nullable=False),
    )
    op.create_index("ix_ticket_history_ticket_id", "ticket_history", ["ticket_id"])
    op.create_index("ix_ticket_history_actor_id", "ticket_history", ["actor_id"])
    op.create_index("timeline", "ticket_history", ["ticket_id", "id"])


def downgrade():
    op.drop_table("ticket_history")
    op.drop_table("tickets")
