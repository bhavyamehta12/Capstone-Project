"""Validate, persist and retrieve scoped ticket attachments."""

import base64
import binascii
import uuid
from app.models import TicketAttachment
from app.services.ticket_commands import AttachmentUpload
from app.services.ticket_history import history
from app.services.ticket_queries import find
from app.utils.decorators import log_activity, login_required, set_audit
from app.utils.errors import InvalidTicketError, require
from pathlib import Path
from sqlalchemy import select


UPLOAD_DIR = Path(".local") / "attachments"


MAX_ATTACHMENT_BYTES = 5 * 1024 * 1024


ALLOWED_EXTENSIONS = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".pdf": "application/pdf",
    ".txt": "text/plain",
    ".log": "text/plain",
    ".csv": "text/csv",
}


def _check_magic(ext: str, raw: bytes):
    if ext == ".png":
        require(raw.startswith(b"\x89PNG\r\n\x1a\n"), "File content does not match PNG format", 422)
    elif ext in (".jpg", ".jpeg"):
        require(raw.startswith(b"\xff\xd8\xff"), "File content does not match JPEG format", 422)
    elif ext == ".pdf":
        require(raw.startswith(b"%PDF-"), "File content does not match PDF format", 422)


@login_required
@log_activity
def add_attachment(db, actor, identifier, body: AttachmentUpload, clock):
    t = find(db, actor, identifier)
    require(t.status not in ("CANCELLED",), "Cannot attach files to cancelled tickets", 409)
    name = Path(body.filename).name
    require(
        name == body.filename and "/" not in body.filename and "\\" not in body.filename and ".." not in name,
        "Invalid filename",
        422,
    )
    ext = Path(name).suffix.lower()
    require(ext in ALLOWED_EXTENSIONS, "Unsupported attachment type. Allowed: png, jpg, jpeg, pdf, txt, log, csv", 422)
    try:
        raw = base64.b64decode(body.content_base64, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise InvalidTicketError("Invalid base64 attachment payload") from exc
    require(0 < len(raw) <= MAX_ATTACHMENT_BYTES, "Attachment must be between 1 byte and 5 MB", 422)
    _check_magic(ext, raw)
    visibility = "PUBLIC" if actor.role == "EMPLOYEE" else body.visibility
    stored_name = f"{uuid.uuid4().hex}{ext}"
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    dest = UPLOAD_DIR / stored_name
    dest.write_bytes(raw)
    record = TicketAttachment(
        ticket_id=t.id,
        uploaded_by=actor.id,
        original_name=name,
        stored_name=stored_name,
        content_type=ALLOWED_EXTENSIONS[ext],
        size_bytes=len(raw),
        visibility=visibility,
        created_at=clock,
    )
    db.add(record)
    db.flush()
    if visibility == "PUBLIC":
        history(db, t, actor, clock, "Attachment added", f"{name} ({len(raw)} bytes)")
    set_audit(
        db,
        action="ticket_attachment_added",
        entity_type="ticket",
        entity_id=t.id,
        entity=t.code,
        new_value={"filename": name, "visibility": visibility, "size_bytes": len(raw)},
    )
    return dict(
        id=record.id,
        code=t.code,
        ticket_id=t.id,
        filename=record.original_name,
        content_type=record.content_type,
        size_bytes=record.size_bytes,
        visibility=record.visibility,
        created_at=record.created_at,
    )


def get_attachment(db, actor, ticket_id, attachment_id):
    t = find(db, actor, ticket_id)
    stmt = select(TicketAttachment).where(
        TicketAttachment.id == attachment_id, TicketAttachment.ticket_id == t.id
    )
    if actor.role == "EMPLOYEE":
        stmt = stmt.where(TicketAttachment.visibility == "PUBLIC")
    record = db.scalar(stmt)
    require(record, "Attachment not found", 404)
    path = (UPLOAD_DIR / record.stored_name).resolve()
    require(path.is_relative_to(UPLOAD_DIR.resolve()) and path.exists(), "Attachment file missing", 404)
    return record, path
