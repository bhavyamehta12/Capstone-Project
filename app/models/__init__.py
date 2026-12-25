"""PostgreSQL persistence mappings."""

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB

from app.database import Base


def key():
    return Column(Integer, primary_key=True)


def field():
    return Column(String, nullable=False)


def ref(table, optional=False):
    return Column(Integer, ForeignKey(table + ".id"), nullable=optional, index=True)


def timestamp():
    return Column(DateTime(timezone=True), nullable=False, server_default=func.now())


class Role(Base):
    __tablename__ = "roles"
    code = Column(String, primary_key=True)
    name = field()
    description = field()
    __table_args__ = (
        CheckConstraint("code IN ('ADMIN','IT_SUPPORT','EMPLOYEE')", name="roles_code_check"),
    )


class User(Base):
    __tablename__ = "users"
    id = key()
    code = Column(String, unique=True, nullable=False)
    email = Column(String, unique=True, nullable=False)
    name = field()
    role = Column(String, ForeignKey("roles.code"), nullable=False, index=True)
    password_hash = field()
    active = Column(Boolean, nullable=False, default=True)
    must_change_password = Column(Boolean, nullable=False, default=False)
    created_at = timestamp()
    updated_at = timestamp()
    version = Column(Integer, nullable=False, default=1)
    __table_args__ = (
        CheckConstraint("role IN ('ADMIN','IT_SUPPORT','EMPLOYEE')", name="users_role_check"),
        CheckConstraint("length(trim(name))>0", name="users_name_check"),
    )


class EmployeeProfile(Base):
    __tablename__ = "employee_profiles"
    id = key()
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False, index=True)
    employee_code = Column(String, unique=True, nullable=False)
    department = Column(String, nullable=False, default="General")
    job_title = Column(String, nullable=False, default="Staff")
    phone = Column(String)
    location = Column(String)
    joined_date = Column(Date)
    updated_at = timestamp()


class Login(Base):
    __tablename__ = "sessions"
    id = key()
    user_id = ref("users")
    digest = Column(String, unique=True, nullable=False)
    expires = Column(DateTime(timezone=True), nullable=False, index=True)
    revoked = Column(Boolean, nullable=False, default=False)


class Audit(Base):
    __tablename__ = "activity_logs"
    id = key()
    actor_id = ref("users", True)
    action = field()
    entity = field()
    entity_type = Column(String, nullable=False, default="system")
    entity_id = Column(Integer)
    previous_value = Column(JSONB)
    new_value = Column(JSONB)
    reason = Column(String)
    created_at = timestamp()
    request_id = field()
    __table_args__ = (
        Index("audit_when", "created_at", "action"),
        Index("audit_entity", "entity_type", "entity_id"),
    )


class AppSetting(Base):
    __tablename__ = "app_settings"
    key = Column(String, primary_key=True)
    value = field()
    description = field()
    updated_by = ref("users", True)
    updated_at = timestamp()


class Device(Base):
    __tablename__ = "assets"
    id = key()
    tag = Column(String, nullable=False, unique=True)
    kind = field()
    brand = field()
    model = field()
    serial = Column(String, nullable=True, unique=True)
    purchased = Column(Date, nullable=False)
    purchase_cost = Column(Numeric(12, 2))
    vendor = Column(String)
    warranty_start = Column(Date)
    warranty_end = Column(Date)
    location = Column(String)
    department = Column(String)
    condition = Column(String, nullable=False, default="GOOD")
    notes = Column(String)
    status = field()
    created_by = ref("users", True)
    created_at = timestamp()
    archived_at = Column(DateTime(timezone=True))
    archive_reason = Column(String)
    version = Column(Integer, default=1, nullable=False)
    __table_args__ = (
        CheckConstraint(
            "status IN ('AVAILABLE','ASSIGNED','UNDER_REPAIR','LOST','RETIRED')",
            name="assets_status_check",
        ),
        CheckConstraint(
            "kind IN ('Laptop','Desktop','Monitor','Keyboard','Mouse','Printer','Other')",
            name="assets_kind_check",
        ),
        CheckConstraint(
            "condition IN ('NEW','GOOD','FAIR','POOR','DAMAGED')",
            name="assets_condition_check",
        ),
        CheckConstraint(
            "purchase_cost IS NULL OR purchase_cost >= 0", name="assets_cost_check"
        ),
        CheckConstraint(
            "warranty_start IS NULL OR warranty_end IS NULL OR warranty_end >= warranty_start",
            name="assets_warranty_check",
        ),
        Index("inventory_state", "status", "kind"),
    )


class Custody(Base):
    __tablename__ = "asset_assignments"
    id = key()
    asset_id = ref("assets")
    employee_id = ref("users")
    assigned_by = ref("users")
    assigned_at = timestamp()
    returned_at = Column(DateTime(timezone=True))
    returned_by = ref("users", True)
    assignment_status = Column(String, nullable=False, default="ACTIVE")
    condition_at_issue = Column(String, nullable=False, default="GOOD")
    condition_at_return = Column(String)
    return_notes = Column(String)
    __table_args__ = (
        Index(
            "one_active", "asset_id", unique=True, postgresql_where=text("returned_at IS NULL")
        ),
        CheckConstraint(
            "returned_at IS NULL OR returned_at >= assigned_at", name="custody_dates_check"
        ),
        CheckConstraint(
            "assignment_status IN ('ACTIVE','RETURNED','TRANSFERRED')",
            name="custody_status_check",
        ),
        CheckConstraint(
            "(returned_at IS NULL) = (assignment_status = 'ACTIVE')",
            name="custody_active_check",
        ),
    )


class AssetMaintenance(Base):
    __tablename__ = "asset_maintenance"
    id = key()
    asset_id = ref("assets")
    ticket_id = ref("tickets", True)
    performed_by = ref("users")
    maintenance_type = Column(String, nullable=False, default="REPAIR")
    diagnosis = field()
    action_taken = field()
    vendor = Column(String)
    cost = Column(Numeric(12, 2))
    status = Column(String, nullable=False, default="OPEN")
    created_at = timestamp()
    completed_at = Column(DateTime(timezone=True))
    __table_args__ = (
        CheckConstraint(
            "maintenance_type IN ('INSPECTION','REPAIR','UPGRADE','PREVENTIVE')",
            name="maintenance_type_check",
        ),
        CheckConstraint(
            "status IN ('OPEN','IN_PROGRESS','COMPLETED')", name="maintenance_status_check"
        ),
        CheckConstraint("cost IS NULL OR cost >= 0", name="maintenance_cost_check"),
    )


class AssetRequest(Base):
    __tablename__ = "asset_requests"
    id = key()
    asset_id = ref("assets")
    employee_id = ref("users")
    request_type = field()
    reason = field()
    status = Column(String, nullable=False, default="PENDING")
    decided_by = ref("users", True)
    decision_note = Column(String)
    created_at = timestamp()
    decided_at = Column(DateTime(timezone=True))
    __table_args__ = (
        CheckConstraint(
            "request_type IN ('RETURN','REPLACEMENT','NEW')", name="asset_req_type_check"
        ),
        CheckConstraint(
            "status IN ('PENDING','APPROVED','REJECTED','COMPLETED')",
            name="asset_req_status_check",
        ),
        Index(
            "one_pending_asset_req",
            "asset_id",
            unique=True,
            postgresql_where=text("status = 'PENDING'"),
        ),
    )


class Ticket(Base):
    __tablename__ = "tickets"
    id = key()
    code = Column(String, nullable=False, unique=True)
    title = field()
    description = field()
    category = field()
    priority = field()
    impact = Column(String, nullable=False, default="MEDIUM")
    urgency = Column(String, nullable=False, default="MEDIUM")
    explanation = field()
    rule = field()
    hours = Column(Integer, nullable=False)
    previous_priority = Column(String)
    previous_hours = Column(Integer)
    previous_sla_deadline = Column(DateTime(timezone=True))
    sla_breach_notified_at = Column(DateTime(timezone=True))
    sla_warning_notified_at = Column(DateTime(timezone=True))
    created_at = timestamp()
    created_by = ref("users")
    assigned_to = ref("users", True)
    assigned_by = ref("users", True)
    assigned_at = Column(DateTime(timezone=True))
    asset_id = ref("assets", True)
    status = field()
    waiting_since = Column(DateTime(timezone=True))
    user_responded_at = Column(DateTime(timezone=True))
    resolution = Column(String)
    resolution_summary = Column(String)
    problem_identified = Column(String)
    work_performed = Column(String)
    solution_applied = Column(String)
    resolution_notes = Column(String)
    resolved_at = Column(DateTime(timezone=True))
    closed_at = Column(DateTime(timezone=True))
    cancelled_at = Column(DateTime(timezone=True))
    cancel_reason = Column(String)
    reopen_reason = Column(String)
    force_close_reason = Column(String)
    version = Column(Integer, nullable=False, default=1)
    __table_args__ = (
        CheckConstraint(
            "priority IN ('CRITICAL','HIGH','MEDIUM','LOW') AND hours>0",
            name="tickets_priority_check",
        ),
        CheckConstraint(
            "impact IN ('LOW','MEDIUM','HIGH') AND urgency IN ('LOW','MEDIUM','HIGH')",
            name="tickets_impact_urgency_check",
        ),
        CheckConstraint(
            "category IN ('HARDWARE','SOFTWARE','NETWORK','ACCESS','OTHER')",
            name="tickets_category_check",
        ),
        CheckConstraint(
            "status IN ('OPEN','ASSIGNED','IN_PROGRESS','WAITING_FOR_USER',"
            "'RESOLVED','REOPENED','CLOSED','CANCELLED')",
            name="tickets_status_check",
        ),
        CheckConstraint(
            "status = 'OPEN' OR status = 'CANCELLED' OR assigned_to IS NOT NULL",
            name="tickets_assigned_check",
        ),
        CheckConstraint(
            "status <> 'OPEN' OR assigned_to IS NULL", name="tickets_open_unassigned_check"
        ),
        CheckConstraint(
            "(status IN ('RESOLVED','CLOSED')) = (resolved_at IS NOT NULL) "
            "AND (resolved_at IS NULL) = (resolution IS NULL)",
            name="tickets_resolved_check",
        ),
        CheckConstraint(
            "(status = 'CLOSED') = (closed_at IS NOT NULL) "
            "AND (status = 'CANCELLED') = (cancelled_at IS NOT NULL)",
            name="tickets_terminal_check",
        ),
        CheckConstraint(
            "(resolved_at IS NULL OR resolved_at >= created_at) "
            "AND (closed_at IS NULL OR closed_at >= resolved_at)",
            name="tickets_timeline_check",
        ),
        Index("assigned_queue", "assigned_to", "status", "created_at"),
    )


class TicketComment(Base):
    __tablename__ = "ticket_comments"
    id = key()
    ticket_id = ref("tickets")
    author_id = ref("users")
    comment_type = field()
    body = field()
    created_at = timestamp()
    __table_args__ = (
        CheckConstraint(
            "comment_type IN ('PUBLIC_COMMENT','INTERNAL_NOTE')",
            name="ticket_comments_type_check",
        ),
        Index("ticket_comments_idx", "ticket_id", "id"),
    )


class TicketAttachment(Base):
    __tablename__ = "ticket_attachments"
    id = key()
    ticket_id = ref("tickets")
    uploaded_by = ref("users")
    original_name = field()
    stored_name = Column(String, nullable=False, unique=True)
    content_type = field()
    size_bytes = Column(Integer, nullable=False)
    visibility = Column(String, nullable=False, default="PUBLIC")
    created_at = timestamp()
    __table_args__ = (
        CheckConstraint(
            "size_bytes > 0 AND size_bytes <= 5242880", name="ticket_attachments_size_check"
        ),
        CheckConstraint(
            "visibility IN ('PUBLIC','INTERNAL')", name="ticket_attachments_vis_check"
        ),
    )


class History(Base):
    __tablename__ = "ticket_history"
    id = key()
    ticket_id = ref("tickets")
    actor_id = ref("users")
    created_at = timestamp()
    message = field()
    event = field()
    previous_value = Column(JSONB)
    new_value = Column(JSONB)
    reason = Column(String)
    __table_args__ = (Index("timeline", "ticket_id", "id"),)


class Notification(Base):
    __tablename__ = "notifications"
    id = key()
    user_id = ref("users")
    kind = field()
    title = field()
    message = field()
    entity_type = Column(String)
    entity_id = Column(Integer)
    read_at = Column(DateTime(timezone=True))
    created_at = timestamp()
    __table_args__ = (Index("user_notifications", "user_id", "read_at", "id"),)

class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"
    id = key()
    user_id = ref("users")
    token_hash = Column(String(64), nullable=False, unique=True)
    otp_hash = Column(String(64))
    verified_at = Column(DateTime(timezone=True))
    attempts = Column(Integer, nullable=False, server_default="0")
    expires_at = Column(DateTime(timezone=True), nullable=False)
    used_at = Column(DateTime(timezone=True))
    created_at = timestamp()
