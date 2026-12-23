"""Redesign schema for normalized roles, rich assets, 8-state tickets, comments, attachments, maintenance, requests, notifications, and audit diffs."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "005"
down_revision = "004"


def upgrade():
    op.execute("CREATE SEQUENCE IF NOT EXISTS asset_tag_numbers START 1050")

    op.create_table(
        "roles",
        sa.Column("code", sa.String(), primary_key=True),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("description", sa.String(), nullable=False),
        sa.CheckConstraint(
            "code IN ('ADMIN','IT_SUPPORT','EMPLOYEE')", name="roles_code_check"
        ),
    )
    op.execute(
        """
        INSERT INTO roles (code, name, description) VALUES
            ('ADMIN', 'Administrator', 'Administrative operations across users, assets, tickets, reports, logs, and settings.'),
            ('IT_SUPPORT', 'IT Support', 'Technical investigation, troubleshooting, maintenance, and resolution of assigned tickets.'),
            ('EMPLOYEE', 'Employee', 'End user who views assigned assets, requests returns, raises tickets, and confirms resolutions.')
        ON CONFLICT (code) DO NOTHING
        """
    )

    op.drop_constraint("users_role_check", "users", type_="check")
    op.execute("UPDATE users SET role = 'IT_SUPPORT' WHERE role = 'SUPPORT'")
    op.add_column(
        "users",
        sa.Column(
            "must_change_password",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
    )
    op.add_column(
        "users",
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.add_column(
        "users",
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_foreign_key("fk_users_role", "users", "roles", ["role"], ["code"])
    op.create_index("ix_users_role", "users", ["role"])
    op.create_check_constraint(
        "users_role_check", "users", "role IN ('ADMIN','IT_SUPPORT','EMPLOYEE')"
    )

    op.create_table(
        "employee_profiles",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id"),
            nullable=False,
            unique=True,
        ),
        sa.Column("employee_code", sa.String(), nullable=False, unique=True),
        sa.Column(
            "department", sa.String(), nullable=False, server_default=sa.text("'General'")
        ),
        sa.Column("job_title", sa.String(), nullable=False, server_default=sa.text("'Staff'")),
        sa.Column("phone", sa.String(), nullable=True),
        sa.Column("location", sa.String(), nullable=True),
        sa.Column("joined_date", sa.Date(), nullable=True),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_employee_profiles_user_id", "employee_profiles", ["user_id"])
    op.execute(
        """
        INSERT INTO employee_profiles (user_id, employee_code, department, job_title)
        SELECT id, code,
               CASE role WHEN 'ADMIN' THEN 'IT Operations' WHEN 'IT_SUPPORT' THEN 'IT Support' ELSE 'General' END,
               CASE role WHEN 'ADMIN' THEN 'Administrator' WHEN 'IT_SUPPORT' THEN 'Support Engineer' ELSE 'Employee' END
        FROM users
        ON CONFLICT (user_id) DO NOTHING
        """
    )

    op.add_column(
        "activity_logs",
        sa.Column(
            "entity_type", sa.String(), nullable=False, server_default=sa.text("'system'")
        ),
    )
    op.add_column("activity_logs", sa.Column("entity_id", sa.Integer(), nullable=True))
    op.add_column("activity_logs", sa.Column("previous_value", JSONB(), nullable=True))
    op.add_column("activity_logs", sa.Column("new_value", JSONB(), nullable=True))
    op.add_column("activity_logs", sa.Column("reason", sa.String(), nullable=True))
    op.create_index("audit_entity", "activity_logs", ["entity_type", "entity_id"])

    op.create_table(
        "app_settings",
        sa.Column("key", sa.String(), primary_key=True),
        sa.Column("value", sa.String(), nullable=False),
        sa.Column("description", sa.String(), nullable=False),
        sa.Column("updated_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_app_settings_updated_by", "app_settings", ["updated_by"])

    op.drop_constraint("assets_kind_check", "assets", type_="check")
    op.alter_column("assets", "serial", existing_type=sa.String(), nullable=True)
    op.add_column("assets", sa.Column("purchase_cost", sa.Numeric(12, 2), nullable=True))
    op.add_column("assets", sa.Column("vendor", sa.String(), nullable=True))
    op.add_column("assets", sa.Column("warranty_start", sa.Date(), nullable=True))
    op.add_column("assets", sa.Column("warranty_end", sa.Date(), nullable=True))
    op.add_column("assets", sa.Column("location", sa.String(), nullable=True))
    op.add_column("assets", sa.Column("department", sa.String(), nullable=True))
    op.add_column(
        "assets",
        sa.Column("condition", sa.String(), nullable=False, server_default=sa.text("'GOOD'")),
    )
    op.add_column("assets", sa.Column("notes", sa.String(), nullable=True))
    op.add_column(
        "assets", sa.Column("created_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=True)
    )
    op.add_column(
        "assets",
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.add_column(
        "assets", sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.add_column("assets", sa.Column("archive_reason", sa.String(), nullable=True))
    op.create_index("ix_assets_created_by", "assets", ["created_by"])
    op.create_check_constraint(
        "assets_kind_check",
        "assets",
        "kind IN ('Laptop','Desktop','Monitor','Keyboard','Mouse','Printer','Other')",
    )
    op.create_check_constraint(
        "assets_condition_check",
        "assets",
        "condition IN ('NEW','GOOD','FAIR','POOR','DAMAGED')",
    )
    op.create_check_constraint(
        "assets_cost_check", "assets", "purchase_cost IS NULL OR purchase_cost >= 0"
    )
    op.create_check_constraint(
        "assets_warranty_check",
        "assets",
        "warranty_start IS NULL OR warranty_end IS NULL OR warranty_end >= warranty_start",
    )

    op.add_column(
        "asset_assignments",
        sa.Column(
            "assignment_status",
            sa.String(),
            nullable=False,
            server_default=sa.text("'ACTIVE'"),
        ),
    )
    op.execute(
        "UPDATE asset_assignments SET assignment_status = 'RETURNED' WHERE returned_at IS NOT NULL"
    )
    op.add_column(
        "asset_assignments",
        sa.Column(
            "condition_at_issue",
            sa.String(),
            nullable=False,
            server_default=sa.text("'GOOD'"),
        ),
    )
    op.add_column(
        "asset_assignments", sa.Column("condition_at_return", sa.String(), nullable=True)
    )
    op.add_column("asset_assignments", sa.Column("return_notes", sa.String(), nullable=True))
    op.create_check_constraint(
        "custody_status_check",
        "asset_assignments",
        "assignment_status IN ('ACTIVE','RETURNED','TRANSFERRED')",
    )
    op.create_check_constraint(
        "custody_active_check",
        "asset_assignments",
        "(returned_at IS NULL) = (assignment_status = 'ACTIVE')",
    )

    op.create_table(
        "asset_maintenance",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("asset_id", sa.Integer(), sa.ForeignKey("assets.id"), nullable=False),
        sa.Column("ticket_id", sa.Integer(), sa.ForeignKey("tickets.id"), nullable=True),
        sa.Column("performed_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column(
            "maintenance_type",
            sa.String(),
            nullable=False,
            server_default=sa.text("'REPAIR'"),
        ),
        sa.Column("diagnosis", sa.String(), nullable=False),
        sa.Column("action_taken", sa.String(), nullable=False),
        sa.Column("vendor", sa.String(), nullable=True),
        sa.Column("cost", sa.Numeric(12, 2), nullable=True),
        sa.Column("status", sa.String(), nullable=False, server_default=sa.text("'OPEN'")),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "maintenance_type IN ('INSPECTION','REPAIR','UPGRADE','PREVENTIVE')",
            name="maintenance_type_check",
        ),
        sa.CheckConstraint(
            "status IN ('OPEN','IN_PROGRESS','COMPLETED')", name="maintenance_status_check"
        ),
        sa.CheckConstraint("cost IS NULL OR cost >= 0", name="maintenance_cost_check"),
    )
    op.create_index("ix_asset_maintenance_asset_id", "asset_maintenance", ["asset_id"])
    op.create_index("ix_asset_maintenance_ticket_id", "asset_maintenance", ["ticket_id"])
    op.create_index(
        "ix_asset_maintenance_performed_by", "asset_maintenance", ["performed_by"]
    )

    op.create_table(
        "asset_requests",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("asset_id", sa.Integer(), sa.ForeignKey("assets.id"), nullable=False),
        sa.Column("employee_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("request_type", sa.String(), nullable=False),
        sa.Column("reason", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False, server_default=sa.text("'PENDING'")),
        sa.Column("decided_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("decision_note", sa.String(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "request_type IN ('RETURN','REPLACEMENT')", name="asset_req_type_check"
        ),
        sa.CheckConstraint(
            "status IN ('PENDING','APPROVED','REJECTED','COMPLETED')",
            name="asset_req_status_check",
        ),
    )
    op.create_index("ix_asset_requests_asset_id", "asset_requests", ["asset_id"])
    op.create_index("ix_asset_requests_employee_id", "asset_requests", ["employee_id"])
    op.create_index("ix_asset_requests_decided_by", "asset_requests", ["decided_by"])
    op.create_index(
        "one_pending_asset_req",
        "asset_requests",
        ["asset_id"],
        unique=True,
        postgresql_where=sa.text("status = 'PENDING'"),
    )

    op.drop_constraint("tickets_category_check", "tickets", type_="check")
    op.drop_constraint("tickets_status_check", "tickets", type_="check")
    op.execute("ALTER TABLE tickets DROP CONSTRAINT IF EXISTS tickets_assigned_check, DROP CONSTRAINT IF EXISTS tickets_check1")
    op.execute("ALTER TABLE tickets DROP CONSTRAINT IF EXISTS tickets_resolved_check, DROP CONSTRAINT IF EXISTS tickets_check2")
    op.execute("ALTER TABLE tickets DROP CONSTRAINT IF EXISTS tickets_timeline_check, DROP CONSTRAINT IF EXISTS tickets_check3")
    op.execute("UPDATE tickets SET category = upper(category)")
    op.add_column(
        "tickets",
        sa.Column("impact", sa.String(), nullable=False, server_default=sa.text("'MEDIUM'")),
    )
    op.add_column(
        "tickets",
        sa.Column("urgency", sa.String(), nullable=False, server_default=sa.text("'MEDIUM'")),
    )
    op.add_column("tickets", sa.Column("previous_priority", sa.String(), nullable=True))
    op.add_column("tickets", sa.Column("previous_hours", sa.Integer(), nullable=True))
    op.add_column(
        "tickets",
        sa.Column("previous_sla_deadline", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "tickets",
        sa.Column("sla_breach_notified_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "tickets",
        sa.Column("sla_warning_notified_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "tickets",
        sa.Column("assigned_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
    )
    op.add_column(
        "tickets", sa.Column("assigned_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.add_column(
        "tickets", sa.Column("waiting_since", sa.DateTime(timezone=True), nullable=True)
    )
    op.add_column(
        "tickets", sa.Column("user_responded_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.add_column("tickets", sa.Column("resolution_summary", sa.String(), nullable=True))
    op.add_column("tickets", sa.Column("problem_identified", sa.String(), nullable=True))
    op.add_column("tickets", sa.Column("work_performed", sa.String(), nullable=True))
    op.add_column("tickets", sa.Column("solution_applied", sa.String(), nullable=True))
    op.add_column("tickets", sa.Column("resolution_notes", sa.String(), nullable=True))
    op.add_column(
        "tickets", sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.add_column("tickets", sa.Column("cancel_reason", sa.String(), nullable=True))
    op.add_column("tickets", sa.Column("reopen_reason", sa.String(), nullable=True))
    op.add_column("tickets", sa.Column("force_close_reason", sa.String(), nullable=True))
    op.create_index("ix_tickets_assigned_by", "tickets", ["assigned_by"])
    op.create_check_constraint(
        "tickets_impact_urgency_check",
        "tickets",
        "impact IN ('LOW','MEDIUM','HIGH') AND urgency IN ('LOW','MEDIUM','HIGH')",
    )
    op.create_check_constraint(
        "tickets_category_check",
        "tickets",
        "category IN ('HARDWARE','SOFTWARE','NETWORK','ACCESS','OTHER')",
    )
    op.create_check_constraint(
        "tickets_status_check",
        "tickets",
        "status IN ('OPEN','ASSIGNED','IN_PROGRESS','WAITING_FOR_USER',"
        "'RESOLVED','REOPENED','CLOSED','CANCELLED')",
    )
    op.create_check_constraint(
        "tickets_assigned_check",
        "tickets",
        "status = 'OPEN' OR status = 'CANCELLED' OR assigned_to IS NOT NULL",
    )
    op.create_check_constraint(
        "tickets_open_unassigned_check",
        "tickets",
        "status <> 'OPEN' OR assigned_to IS NULL",
    )
    op.create_check_constraint(
        "tickets_terminal_check",
        "tickets",
        "(status = 'CLOSED') = (closed_at IS NOT NULL) "
        "AND (status = 'CANCELLED') = (cancelled_at IS NOT NULL)",
    )
    op.create_check_constraint(
        "tickets_timeline_check",
        "tickets",
        "(resolved_at IS NULL OR resolved_at >= created_at) "
        "AND (closed_at IS NULL OR closed_at >= resolved_at)",
    )

    op.create_table(
        "ticket_comments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("ticket_id", sa.Integer(), sa.ForeignKey("tickets.id"), nullable=False),
        sa.Column("author_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("comment_type", sa.String(), nullable=False),
        sa.Column("body", sa.String(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint(
            "comment_type IN ('PUBLIC_COMMENT','INTERNAL_NOTE')",
            name="ticket_comments_type_check",
        ),
    )
    op.create_index("ix_ticket_comments_ticket_id", "ticket_comments", ["ticket_id"])
    op.create_index("ix_ticket_comments_author_id", "ticket_comments", ["author_id"])
    op.create_index("ticket_comments_idx", "ticket_comments", ["ticket_id", "id"])
    op.execute(
        """
        INSERT INTO ticket_comments (ticket_id, author_id, comment_type, body, created_at)
        SELECT ticket_id, actor_id, 'PUBLIC_COMMENT', message, created_at
        FROM ticket_history WHERE event = 'Comment'
        """
    )

    op.create_table(
        "ticket_attachments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("ticket_id", sa.Integer(), sa.ForeignKey("tickets.id"), nullable=False),
        sa.Column("uploaded_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("original_name", sa.String(), nullable=False),
        sa.Column("stored_name", sa.String(), nullable=False, unique=True),
        sa.Column("content_type", sa.String(), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column(
            "visibility", sa.String(), nullable=False, server_default=sa.text("'PUBLIC'")
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint(
            "size_bytes > 0 AND size_bytes <= 5242880", name="ticket_attachments_size_check"
        ),
        sa.CheckConstraint(
            "visibility IN ('PUBLIC','INTERNAL')", name="ticket_attachments_vis_check"
        ),
    )
    op.create_index("ix_ticket_attachments_ticket_id", "ticket_attachments", ["ticket_id"])
    op.create_index("ix_ticket_attachments_uploaded_by", "ticket_attachments", ["uploaded_by"])

    op.add_column("ticket_history", sa.Column("previous_value", JSONB(), nullable=True))
    op.add_column("ticket_history", sa.Column("new_value", JSONB(), nullable=True))
    op.add_column("ticket_history", sa.Column("reason", sa.String(), nullable=True))

    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("message", sa.String(), nullable=False),
        sa.Column("entity_type", sa.String(), nullable=True),
        sa.Column("entity_id", sa.Integer(), nullable=True),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_notifications_user_id", "notifications", ["user_id"])
    op.create_index("user_notifications", "notifications", ["user_id", "read_at", "id"])


def downgrade():
    op.drop_table("notifications")
    op.drop_column("ticket_history", "reason")
    op.drop_column("ticket_history", "new_value")
    op.drop_column("ticket_history", "previous_value")
    op.drop_table("ticket_attachments")
    op.drop_table("ticket_comments")

    op.execute("ALTER TABLE tickets DROP CONSTRAINT IF EXISTS tickets_timeline_check")
    op.execute("ALTER TABLE tickets DROP CONSTRAINT IF EXISTS tickets_terminal_check")
    op.execute("ALTER TABLE tickets DROP CONSTRAINT IF EXISTS tickets_open_unassigned_check")
    op.execute("ALTER TABLE tickets DROP CONSTRAINT IF EXISTS tickets_assigned_check")
    op.execute("ALTER TABLE tickets DROP CONSTRAINT IF EXISTS tickets_status_check")
    op.execute("ALTER TABLE tickets DROP CONSTRAINT IF EXISTS tickets_category_check")
    op.execute("ALTER TABLE tickets DROP CONSTRAINT IF EXISTS tickets_impact_urgency_check")
    op.drop_index("ix_tickets_assigned_by", table_name="tickets")
    for col in (
        "force_close_reason",
        "reopen_reason",
        "cancel_reason",
        "cancelled_at",
        "resolution_notes",
        "solution_applied",
        "work_performed",
        "problem_identified",
        "resolution_summary",
        "user_responded_at",
        "waiting_since",
        "assigned_at",
        "assigned_by",
        "sla_warning_notified_at",
        "sla_breach_notified_at",
        "previous_sla_deadline",
        "previous_hours",
        "previous_priority",
        "urgency",
        "impact",
    ):
        op.drop_column("tickets", col)
    op.execute("UPDATE tickets SET status = 'OPEN', assigned_to = NULL WHERE status = 'CANCELLED'")
    op.execute("UPDATE tickets SET status = 'IN_PROGRESS' WHERE status IN ('WAITING_FOR_USER','REOPENED')")
    op.execute("UPDATE tickets SET category = initcap(lower(category))")
    op.create_check_constraint(
        "tickets_category_check",
        "tickets",
        "category IN ('Hardware','Software','Network','Access','Other')",
    )
    op.create_check_constraint(
        "tickets_status_check",
        "tickets",
        "status IN ('OPEN','ASSIGNED','IN_PROGRESS','RESOLVED','CLOSED')",
    )
    op.create_check_constraint(
        "tickets_assigned_check", "tickets", "(status='OPEN') = (assigned_to IS NULL)"
    )
    op.create_check_constraint(
        "tickets_timeline_check",
        "tickets",
        "(status='CLOSED')=(closed_at IS NOT NULL) "
        "AND resolved_at>=created_at AND closed_at>=resolved_at",
    )

    op.drop_table("asset_requests")
    op.drop_table("asset_maintenance")

    op.execute("ALTER TABLE asset_assignments DROP CONSTRAINT IF EXISTS custody_active_check")
    op.execute("ALTER TABLE asset_assignments DROP CONSTRAINT IF EXISTS custody_status_check")
    for col in ("return_notes", "condition_at_return", "condition_at_issue", "assignment_status"):
        op.drop_column("asset_assignments", col)

    op.execute("ALTER TABLE assets DROP CONSTRAINT IF EXISTS assets_warranty_check")
    op.execute("ALTER TABLE assets DROP CONSTRAINT IF EXISTS assets_cost_check")
    op.execute("ALTER TABLE assets DROP CONSTRAINT IF EXISTS assets_condition_check")
    op.execute("ALTER TABLE assets DROP CONSTRAINT IF EXISTS assets_kind_check")
    op.drop_index("ix_assets_created_by", table_name="assets")
    for col in (
        "archive_reason",
        "archived_at",
        "created_at",
        "created_by",
        "notes",
        "condition",
        "department",
        "location",
        "warranty_end",
        "warranty_start",
        "vendor",
        "purchase_cost",
    ):
        op.drop_column("assets", col)
    op.execute("UPDATE assets SET kind = 'Laptop' WHERE kind IN ('Desktop','Other')")
    op.execute("UPDATE assets SET serial = 'RESTORED-' || id WHERE serial IS NULL")
    op.alter_column("assets", "serial", existing_type=sa.String(), nullable=False)
    op.create_check_constraint(
        "assets_kind_check",
        "assets",
        "kind IN ('Laptop','Monitor','Keyboard','Mouse','Printer')",
    )

    op.drop_table("app_settings")
    op.drop_index("audit_entity", table_name="activity_logs")
    for col in ("reason", "new_value", "previous_value", "entity_id", "entity_type"):
        op.drop_column("activity_logs", col)
    op.drop_table("employee_profiles")

    op.execute("ALTER TABLE users DROP CONSTRAINT IF EXISTS users_role_check")
    op.drop_index("ix_users_role", table_name="users")
    op.drop_constraint("fk_users_role", "users", type_="foreignkey")
    op.drop_column("users", "updated_at")
    op.drop_column("users", "created_at")
    op.drop_column("users", "must_change_password")
    op.execute("UPDATE users SET role = 'SUPPORT' WHERE role = 'IT_SUPPORT'")
    op.create_check_constraint(
        "users_role_check", "users", "role IN ('ADMIN','EMPLOYEE','SUPPORT')"
    )
    op.drop_table("roles")
    op.execute("DROP SEQUENCE IF EXISTS asset_tag_numbers")
