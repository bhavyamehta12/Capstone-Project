"""Asset policies, composed specifications, requests, maintenance and atomic custody changes."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Literal

from sqlalchemy import select, text

from app.database.repositories import current, fetch
from app.models import AssetMaintenance, AssetRequest, Custody, Device, Ticket, User
from app.schemas import Change, Input, Name, OptionalName, OptionalText, Text
from app.services.accounts import now
from app.services.notifications import notify_admins, notify_user
from app.utils.decorators import admin_required, log_activity, login_required, set_audit
from app.utils.errors import InvalidAssetError, InvalidStatusTransitionError, require

AssetKind = Literal["Laptop", "Desktop", "Monitor", "Printer", "Keyboard", "Mouse", "Other"]
AssetCondition = Literal["NEW", "GOOD", "FAIR", "POOR", "DAMAGED"]
AssetStatus = Literal["AVAILABLE", "ASSIGNED", "UNDER_REPAIR", "LOST", "RETIRED"]
TAG_PREFIX = {
    "Laptop": "LAP",
    "Desktop": "DSK",
    "Monitor": "MON",
    "Printer": "PRI",
    "Keyboard": "KEY",
    "Mouse": "MOU",
    "Other": "OTH",
}


@dataclass(frozen=True)
class Specs:
    brand: str
    model: str


class Asset:
    steps = ()

    def __init__(self, spec):
        self._spec = spec

    def checklist(self):
        return [f"Confirm {self._spec.brand} {self._spec.model} identity", *self.steps]


class Laptop(Asset):
    steps = ["Check charger and power LED", "Disconnect dock and restart"]


class Desktop(Asset):
    steps = ["Verify power cable and PSU switch", "Check display cable on GPU/motherboard"]


class Monitor(Asset):
    steps = ["Select the correct input", "Reseat display cable"]


class Printer(Asset):
    steps = ["Inspect paper path", "Check the print queue"]


class Keyboard(Asset):
    steps = ["Check keyboard layout", "Test another USB port"]


class Mouse(Asset):
    steps = ["Check sensor surface", "Check battery or cable"]


class Other(Asset):
    steps = ["Inspect exterior and ports", "Confirm accessory connections"]


kinds = {cls.__name__: cls for cls in Asset.__subclasses__()}


class Create(Input):
    tag: OptionalName = None
    kind: AssetKind
    brand: Name
    model: Name
    serial: OptionalName = None
    purchased: date
    purchase_cost: Decimal | None = None
    vendor: OptionalName = None
    warranty_start: date | None = None
    warranty_end: date | None = None
    location: OptionalName = None
    department: OptionalName = None
    condition: AssetCondition = "NEW"
    notes: OptionalText = None


class Update(Change):
    brand: Name
    model: Name
    status: AssetStatus
    serial: OptionalName = None
    purchase_cost: Decimal | None = None
    vendor: OptionalName = None
    warranty_start: date | None = None
    warranty_end: date | None = None
    location: OptionalName = None
    department: OptionalName = None
    condition: AssetCondition | None = None
    notes: OptionalText = None
    reason: OptionalText = None


class Assign(Change):
    employee_id: int
    condition_at_issue: AssetCondition = "GOOD"


class Transfer(Change):
    assignment_id: int
    employee_id: int
    condition_at_return: AssetCondition = "GOOD"
    condition_at_issue: AssetCondition = "GOOD"
    reason: Text


class Return(Change):
    assignment_id: int
    status: Literal["AVAILABLE", "UNDER_REPAIR", "RETIRED", "LOST"] = "AVAILABLE"
    condition_at_return: AssetCondition = "GOOD"
    return_notes: OptionalText = None
    request_id: int | None = None


class Retire(Change):
    reason: Text


class Archive(Change):
    reason: Text


class NewRequest(Input):
    asset_id: int
    reason: Text
    request_type: Literal["NEW"] = "NEW"


class ReturnRequestCreate(Input):
    request_type: Literal["RETURN", "REPLACEMENT"] = "RETURN"
    reason: Text


class ReturnRequestDecision(Input):
    decision: Literal["APPROVED", "REJECTED"]
    decision_note: Text


class MaintenanceCreate(Input):
    ticket_id: int | None = None
    maintenance_type: Literal["INSPECTION", "REPAIR", "UPGRADE", "PREVENTIVE"] = "REPAIR"
    diagnosis: Text
    action_taken: Text
    vendor: OptionalName = None
    cost: Decimal | None = None
    status: Literal["OPEN", "IN_PROGRESS", "COMPLETED"] = "IN_PROGRESS"


def held(db, device):
    return db.scalar(
        select(Custody).where(Custody.asset_id == device.id, Custody.returned_at.is_(None))
    )


def _validate_dates_and_cost(purchased, cost, warranty_start, warranty_end):
    if purchased > now().date():
        raise InvalidAssetError("Purchase date cannot be in the future")
    if cost is not None and cost < 0:
        raise InvalidAssetError("Purchase cost cannot be negative")
    if warranty_start and warranty_end and warranty_end < warranty_start:
        raise InvalidAssetError("Warranty end date must follow warranty start date")
    if warranty_start and warranty_start < purchased:
        raise InvalidAssetError("Warranty start date cannot precede purchase date")


def _serialize_history_row(db, entry):
    return dict(
        id=entry.id,
        asset_id=entry.asset_id,
        employee_id=entry.employee_id,
        employee=db.get(User, entry.employee_id).name,
        assigned_by=db.get(User, entry.assigned_by).name,
        start=entry.assigned_at,
        end=entry.returned_at,
        returned_by=db.get(User, entry.returned_by).name if entry.returned_by else None,
        assignment_status=entry.assignment_status,
        condition_at_issue=entry.condition_at_issue,
        condition_at_return=entry.condition_at_return,
        return_notes=entry.return_notes,
    )


def view(db, device, detail=False, admin=False, actor=None):
    is_admin = admin or (actor is not None and actor.role == "ADMIN")
    is_employee = actor is not None and actor.role == "EMPLOYEE"
    keys = (
        "id",
        "tag",
        "kind",
        "brand",
        "model",
        "serial",
        "purchased",
        "warranty_start",
        "warranty_end",
        "location",
        "department",
        "condition",
        "status",
        "version",
        "archived_at",
    )
    result = {k: getattr(device, k) for k in keys}
    if is_admin:
        result.update(
            purchase_cost=float(device.purchase_cost) if device.purchase_cost is not None else None,
            vendor=device.vendor,
            notes=device.notes,
            created_by=device.created_by,
            created_at=device.created_at,
            archive_reason=device.archive_reason,
        )
    elif detail:
        result["notes"] = device.notes
    row = held(db, device)
    if row and (is_admin or (actor and row.employee_id == actor.id)):
        result.update(
            holder=db.get(User, row.employee_id).name,
            assignment_id=row.id,
            holder_id=row.employee_id,
        )
    if detail:
        result["checks"] = kinds[device.kind](Specs(device.brand, device.model)).checklist()
        if is_admin:
            result["history"] = [
                _serialize_history_row(db, c)
                for c in db.scalars(
                    select(Custody)
                    .where(Custody.asset_id == device.id)
                    .order_by(Custody.id.desc())
                )
            ]
        elif is_employee:
            result["history"] = [
                _serialize_history_row(db, c)
                for c in db.scalars(
                    select(Custody)
                    .where(Custody.asset_id == device.id, Custody.employee_id == actor.id)
                    .order_by(Custody.id.desc())
                )
            ]
    return result


def asset_history(db, actor, asset_id):
    device = db.scalar(visible(db, actor).where(Device.id == asset_id))
    require(device, "Asset not found", 404)
    stmt = select(Custody).where(Custody.asset_id == device.id).order_by(Custody.id.desc())
    if actor.role == "EMPLOYEE":
        stmt = stmt.where(Custody.employee_id == actor.id)
    elif actor.role == "IT_SUPPORT":
        require(False, "Only administrators and owning employees can view custody history", 403)
    return [_serialize_history_row(db, c) for c in db.scalars(stmt)]


def _next_tag(db, kind):
    number = db.scalar(text("SELECT nextval('asset_tag_numbers')"))
    return f"{TAG_PREFIX[kind]}-{number}"


@admin_required
@log_activity
def create_asset(db, actor, body):
    _validate_dates_and_cost(
        body.purchased, body.purchase_cost, body.warranty_start, body.warranty_end
    )
    tag = body.tag.upper() if body.tag else _next_tag(db, body.kind)
    serial = body.serial.upper() if body.serial else None
    item = Device(
        tag=tag,
        kind=body.kind,
        brand=body.brand,
        model=body.model,
        serial=serial,
        purchased=body.purchased,
        purchase_cost=body.purchase_cost,
        vendor=body.vendor,
        warranty_start=body.warranty_start,
        warranty_end=body.warranty_end,
        location=body.location,
        department=body.department,
        condition=body.condition,
        notes=body.notes,
        status="AVAILABLE",
        created_by=actor.id,
        created_at=now(),
    )
    db.add(item)
    db.flush()
    set_audit(
        db,
        action="asset_created",
        entity_type="asset",
        entity_id=item.id,
        entity=item.tag,
        new_value={"tag": item.tag, "kind": item.kind, "status": "AVAILABLE", "serial": serial},
    )
    return view(db, item, admin=True)


@admin_required
@log_activity
def edit_asset(db, actor, identifier, body):
    item = fetch(db, Device, identifier, lock=True)
    current(item, body.version)
    require(item.archived_at is None, "Archived assets cannot be modified", 409)
    _validate_dates_and_cost(
        item.purchased,
        body.purchase_cost if "purchase_cost" in body.model_fields_set else item.purchase_cost,
        body.warranty_start if "warranty_start" in body.model_fields_set else item.warranty_start,
        body.warranty_end if "warranty_end" in body.model_fields_set else item.warranty_end,
    )
    choices = {
        "AVAILABLE": ["UNDER_REPAIR", "RETIRED", "LOST"],
        "UNDER_REPAIR": ["AVAILABLE", "RETIRED", "LOST"],
        "LOST": ["AVAILABLE", "UNDER_REPAIR", "RETIRED"],
    }
    if item.status == "RETIRED" or (
        body.status != item.status and body.status not in choices.get(item.status, [])
    ):
        raise InvalidStatusTransitionError(
            "Return assigned equipment before changing status. Retired assets are final."
        )
    if item.status == "LOST" and body.status == "AVAILABLE":
        require(body.reason, "Document inspection notes before restoring a lost asset", 422)
    before = {
        "brand": item.brand,
        "model": item.model,
        "status": item.status,
        "condition": item.condition,
        "location": item.location,
        "department": item.department,
    }
    item.brand = body.brand
    item.model = body.model
    item.status = body.status
    for attr in (
        "purchase_cost",
        "vendor",
        "warranty_start",
        "warranty_end",
        "location",
        "department",
        "notes",
    ):
        if attr in body.model_fields_set:
            setattr(item, attr, getattr(body, attr))
    if "serial" in body.model_fields_set:
        item.serial = body.serial.upper() if body.serial else None
    if body.condition is not None:
        item.condition = body.condition
    after = {
        "brand": item.brand,
        "model": item.model,
        "status": item.status,
        "condition": item.condition,
        "location": item.location,
        "department": item.department,
    }
    action = "asset_retired" if body.status == "RETIRED" and before["status"] != "RETIRED" else "asset_updated"
    set_audit(
        db,
        action=action,
        entity_type="asset",
        entity_id=item.id,
        entity=item.tag,
        previous_value=before,
        new_value=after,
        reason=body.reason,
    )
    return view(db, item, admin=True)


@admin_required
@log_activity
def retire_asset(db, actor, identifier, version, reason="Retired by administrator"):
    item = fetch(db, Device, identifier, lock=True)
    current(item, version)
    require(item.status != "ASSIGNED" and held(db, item) is None, "Return assigned equipment before retiring", 409)
    require(item.status != "RETIRED", "Asset is already retired", 409)
    before = {"status": item.status}
    item.status = "RETIRED"
    set_audit(
        db,
        action="asset_retired",
        entity_type="asset",
        entity_id=item.id,
        entity=item.tag,
        previous_value=before,
        new_value={"status": "RETIRED"},
        reason=reason,
    )
    return view(db, item, admin=True)


@admin_required
@log_activity
def archive_asset(db, actor, identifier, body):
    item = fetch(db, Device, identifier, lock=True)
    current(item, body.version)
    require(held(db, item) is None and item.status != "ASSIGNED", "Return assigned equipment before archiving", 409)
    has_history = db.scalar(select(Custody.id).where(Custody.asset_id == item.id).limit(1))
    has_tickets = db.scalar(select(Ticket.id).where(Ticket.asset_id == item.id).limit(1))
    has_maint = db.scalar(select(AssetMaintenance.id).where(AssetMaintenance.asset_id == item.id).limit(1))
    require(
        not (has_history or has_tickets or has_maint),
        "Assets with history cannot be archived as mistaken entries; retire the asset instead",
        409,
    )
    before = {"status": item.status, "archived_at": None}
    stamp = now()
    item.archived_at = stamp
    item.archive_reason = body.reason
    item.status = "RETIRED"
    set_audit(
        db,
        action="asset_archived",
        entity_type="asset",
        entity_id=item.id,
        entity=item.tag,
        previous_value=before,
        new_value={"status": "RETIRED", "archived_at": stamp.isoformat()},
        reason=body.reason,
    )
    return view(db, item, admin=True)


@admin_required
@log_activity
def assign_asset(db, actor, identifier, body):
    employee = fetch(db, User, body.employee_id, lock=True)
    require(
        employee.active and employee.role in ("ADMIN","EMPLOYEE","IT_SUPPORT"),
        "Select an active employee",
        422,
    )
    item = fetch(db, Device, identifier, lock=True)
    current(item, body.version)
    require(item.archived_at is None, "Archived assets cannot be assigned", 409)
    previous = held(db, item)
    require(
        item.status == "AVAILABLE" and previous is None,
        "Only AVAILABLE assets without an active assignment can be assigned. Use return or transfer.",
        409,
    )
    stamp = now()
    before = {"status": item.status, "employee_id": None}
    db.add(
        Custody(
            asset_id=item.id,
            employee_id=employee.id,
            assigned_at=stamp,
            assigned_by=actor.id,
            assignment_status="ACTIVE",
            condition_at_issue=body.condition_at_issue,
        )
    )
    item.status = "ASSIGNED"
    item.condition = body.condition_at_issue
    db.flush()
    notify_user(
        db,
        employee.id,
        "asset.assigned",
        f"Asset assigned: {item.tag}",
        f"{item.brand} {item.model} ({item.tag}) has been assigned to you.",
        "asset",
        item.id,
    )
    set_audit(
        db,
        action="asset_assigned",
        entity_type="asset",
        entity_id=item.id,
        entity=item.tag,
        previous_value=before,
        new_value={"status": "ASSIGNED", "employee_id": employee.id, "condition": body.condition_at_issue},
    )
    return view(db, item, admin=True)


@admin_required
@log_activity
def transfer_asset(db, actor, identifier, body):
    employee = fetch(db, User, body.employee_id, lock=True)
    require(
        employee.active and employee.role in ("ADMIN","EMPLOYEE","IT_SUPPORT"),
        "Select an active employee",
        422,
    )
    item = fetch(db, Device, identifier, lock=True)
    current(item, body.version)
    previous = held(db, item)
    require(
        item.status == "ASSIGNED" and previous and previous.id == body.assignment_id,
        "Assignment changed or asset is not currently assigned",
        409,
    )
    require(previous.employee_id != employee.id, "Already assigned to that employee", 409)
    stamp = now()
    old_holder_id = previous.employee_id
    db.info["former"] = old_holder_id
    previous.returned_at = stamp
    previous.returned_by = actor.id
    previous.assignment_status = "TRANSFERRED"
    previous.condition_at_return = body.condition_at_return
    previous.return_notes = body.reason
    db.flush()
    db.add(
        Custody(
            asset_id=item.id,
            employee_id=employee.id,
            assigned_at=stamp,
            assigned_by=actor.id,
            assignment_status="ACTIVE",
            condition_at_issue=body.condition_at_issue,
        )
    )
    item.condition = body.condition_at_issue
    db.flush()
    notify_user(
        db,
        old_holder_id,
        "asset.transferred",
        f"Asset transferred: {item.tag}",
        f"{item.tag} was transferred from your custody. Reason: {body.reason}",
        "asset",
        item.id,
    )
    notify_user(
        db,
        employee.id,
        "asset.assigned",
        f"Asset transferred to you: {item.tag}",
        f"{item.brand} {item.model} ({item.tag}) has been transferred to you.",
        "asset",
        item.id,
    )
    set_audit(
        db,
        action="asset_transferred",
        entity_type="asset",
        entity_id=item.id,
        entity=item.tag,
        previous_value={"employee_id": old_holder_id},
        new_value={"employee_id": employee.id, "condition": body.condition_at_issue},
        reason=body.reason,
    )
    return view(db, item, admin=True)


@admin_required
@log_activity
def return_asset(db, actor, identifier, body):
    item = fetch(db, Device, identifier, lock=True)
    current(item, body.version)
    row = held(db, item)
    require(
        row and row.id == body.assignment_id,
        "Assignment changed or equipment already returned",
        409,
    )
    stamp = now()
    old_holder = row.employee_id
    db.info["former"] = old_holder
    row.returned_at = stamp
    row.returned_by = actor.id
    row.assignment_status = "RETURNED"
    row.condition_at_return = body.condition_at_return
    row.return_notes = body.return_notes
    before = {"status": item.status, "condition": item.condition, "employee_id": old_holder}
    item.status = body.status
    item.condition = body.condition_at_return
    pending = db.scalars(
        select(AssetRequest).where(
            AssetRequest.asset_id == item.id,
            AssetRequest.employee_id == old_holder,
            AssetRequest.status.in_(("PENDING", "APPROVED")),
        )
    ).all()
    for req in pending:
        req.status = "COMPLETED"
        req.decided_by = req.decided_by or actor.id
        req.decided_at = req.decided_at or stamp
        req.decision_note = req.decision_note or (body.return_notes or "Return processed")
    db.flush()
    notify_user(
        db,
        old_holder,
        "asset.returned",
        f"Asset return completed: {item.tag}",
        f"Your return for {item.tag} was processed. New status: {item.status}.",
        "asset",
        item.id,
    )
    set_audit(
        db,
        action="asset_returned",
        entity_type="asset",
        entity_id=item.id,
        entity=item.tag,
        previous_value=before,
        new_value={"status": item.status, "condition": item.condition, "employee_id": None},
        reason=body.return_notes,
    )
    return view(db, item, admin=True)


def _serialize_request(db, req):
    asset = db.get(Device, req.asset_id)
    emp = db.get(User, req.employee_id)
    return dict(
        id=req.id,
        asset_id=req.asset_id,
        asset_tag=asset.tag,
        asset_label=f"{asset.brand} {asset.model}",
        employee_id=req.employee_id,
        employee=emp.name,
        request_type=req.request_type,
        reason=req.reason,
        status=req.status,
        decided_by=db.get(User, req.decided_by).name if req.decided_by else None,
        decision_note=req.decision_note,
        created_at=req.created_at,
        decided_at=req.decided_at,
    )


@login_required
@log_activity
def create_asset_request(db, actor, asset_id, body):
    require(actor.role in ("EMPLOYEE", "IT_SUPPORT"))
    item = fetch(db, Device, asset_id, lock=True)
    row = held(db, item)
    if body.request_type == "NEW":
        require(item.status == "AVAILABLE" and not item.archived_at and not row, "Equipment unavailable", 409)
    else:
        require(row and row.employee_id == actor.id, "Asset not found", 404)
    exists = db.scalar(
        select(AssetRequest.id).where(
            AssetRequest.asset_id == item.id, AssetRequest.status == "PENDING"
        )
    )
    require(not exists, "A pending request already exists for this asset", 409)
    req = AssetRequest(
        asset_id=item.id,
        employee_id=actor.id,
        request_type=body.request_type,
        reason=body.reason,
        status="PENDING",
        created_at=now(),
    )
    db.add(req)
    db.flush()
    notify_admins(
        db,
        "asset.request",
        f"{body.request_type.title()} request: {item.tag}",
        f"{actor.name} requested a {body.request_type.lower()} for {item.tag}.",
        "asset",
        item.id,
    )
    set_audit(
        db,
        action="asset_request_created",
        entity_type="asset_request",
        entity_id=req.id,
        entity=item.tag,
        new_value={"request_type": body.request_type, "status": "PENDING"},
        reason=body.reason,
    )
    return _serialize_request(db, req)


@admin_required
@log_activity
def decide_asset_request(db, actor, request_id, body):
    req = fetch(db, AssetRequest, request_id, lock=True)
    require(req.status == "PENDING", "This request has already been reviewed", 409)
    asset = db.get(Device, req.asset_id)
    if req.request_type == "NEW" and body.decision == "APPROVED":
        assign_asset(db, actor, asset.id, Assign(employee_id=req.employee_id, version=asset.version, condition_at_issue=asset.condition))
    req.status = body.decision
    req.decided_by = actor.id
    req.decision_note = body.decision_note
    req.decided_at = now()
    db.flush()
    notify_user(
        db,
        req.employee_id,
        "asset.request.decided",
        f"Request {body.decision.lower()}: {asset.tag}",
        f"Your {req.request_type.lower()} request for {asset.tag} was {body.decision.lower()}. {body.decision_note}",
        "asset",
        asset.id,
    )
    set_audit(
        db,
        action="asset_request_decided",
        entity_type="asset_request",
        entity_id=req.id,
        entity=asset.tag,
        previous_value={"status": "PENDING"},
        new_value={"status": req.status},
        reason=body.decision_note,
    )
    return _serialize_request(db, req)


def list_maintenance(db, actor, asset_id):
    device = db.scalar(visible(db, actor).where(Device.id == asset_id))
    require(device, "Asset not found", 404)
    rows = db.scalars(
        select(AssetMaintenance)
        .where(AssetMaintenance.asset_id == device.id)
        .order_by(AssetMaintenance.id.desc())
    ).all()
    is_admin = actor.role == "ADMIN"
    return [
        dict(
            id=r.id,
            asset_id=r.asset_id,
            ticket_id=r.ticket_id,
            performed_by=db.get(User, r.performed_by).name,
            maintenance_type=r.maintenance_type,
            diagnosis=r.diagnosis,
            action_taken=r.action_taken,
            vendor=r.vendor if is_admin else None,
            cost=float(r.cost) if (is_admin and r.cost is not None) else None,
            status=r.status,
            created_at=r.created_at,
            completed_at=r.completed_at,
        )
        for r in rows
    ]


@login_required
@log_activity
def add_maintenance(db, actor, asset_id, body):
    require(actor.role in ("ADMIN", "IT_SUPPORT"))
    device = fetch(db, Device, asset_id, lock=True)
    if actor.role == "IT_SUPPORT":
        require(
            db.scalar(
                select(Ticket.id).where(
                    Ticket.asset_id == device.id,
                    Ticket.assigned_to == actor.id,
                    Ticket.status.in_(
                        ("ASSIGNED", "IN_PROGRESS", "WAITING_FOR_USER", "REOPENED")
                    ),
                )
            ),
            "You can only add maintenance findings for assets on your active assigned tickets",
            403,
        )
    if body.ticket_id is not None:
        ticket = fetch(db, Ticket, body.ticket_id)
        require(ticket.asset_id == device.id, "Ticket is not linked to this asset", 422)
        if actor.role == "IT_SUPPORT":
            require(ticket.assigned_to == actor.id, "Ticket is not assigned to you", 403)
    stamp = now()
    record = AssetMaintenance(
        asset_id=device.id,
        ticket_id=body.ticket_id,
        performed_by=actor.id,
        maintenance_type=body.maintenance_type,
        diagnosis=body.diagnosis,
        action_taken=body.action_taken,
        vendor=body.vendor if actor.role == "ADMIN" else None,
        cost=body.cost if actor.role == "ADMIN" else None,
        status=body.status,
        created_at=stamp,
        completed_at=stamp if body.status == "COMPLETED" else None,
    )
    db.add(record)
    db.flush()
    set_audit(
        db,
        action="asset_maintenance_recorded",
        entity_type="asset",
        entity_id=device.id,
        entity=device.tag,
        new_value={"maintenance_type": body.maintenance_type, "status": body.status},
        reason=body.diagnosis,
    )
    return dict(
        id=record.id,
        tag=device.tag,
        asset_id=device.id,
        ticket_id=record.ticket_id,
        performed_by=actor.name,
        maintenance_type=record.maintenance_type,
        diagnosis=record.diagnosis,
        action_taken=record.action_taken,
        vendor=record.vendor,
        cost=float(record.cost) if record.cost is not None else None,
        status=record.status,
        created_at=record.created_at,
        completed_at=record.completed_at,
    )


def visible(db, actor):
    stmt = select(Device)
    if actor.role == "ADMIN":
        return stmt
    if actor.role == "EMPLOYEE":
        holders = select(Custody.asset_id).where(
            Custody.returned_at.is_(None), Custody.employee_id == actor.id
        )
        return stmt.where(Device.id.in_(holders))
    # IT_SUPPORT sees only assets explicitly linked to tickets assigned to them.
    linked = select(Ticket.asset_id).where(
        Ticket.assigned_to == actor.id, Ticket.asset_id.is_not(None)
    )
    return stmt.where(Device.id.in_(linked) | Device.id.in_(select(Custody.asset_id).where(Custody.employee_id == actor.id, Custody.returned_at.is_(None))))
