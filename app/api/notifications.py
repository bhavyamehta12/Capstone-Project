"""User-scoped notifications API."""

from fastapi import APIRouter, Depends
from sqlalchemy import func, select, update

from app.api.accounts import principal
from app.database import session
from app.models import Notification
from app.services.accounts import now
from app.utils.errors import require

router = APIRouter()


@router.get("/notifications")
def list_notifications(
    unread_only: bool = False,
    limit: int = 30,
    actor=Depends(principal),
    db=Depends(session),
):
    require(1 <= limit <= 100, "Invalid limit", 422)
    stmt = select(Notification).where(Notification.user_id == actor.id)
    if unread_only:
        stmt = stmt.where(Notification.read_at.is_(None))
    rows = db.scalars(stmt.order_by(Notification.id.desc()).limit(limit)).all()
    unread = db.scalar(
        select(func.count(Notification.id)).where(
            Notification.user_id == actor.id, Notification.read_at.is_(None)
        )
    )
    return {
        "unread": unread or 0,
        "items": [
            dict(
                id=n.id,
                kind=n.kind,
                title=n.title,
                message=n.message,
                entity_type=n.entity_type,
                entity_id=n.entity_id,
                read_at=n.read_at,
                created_at=n.created_at,
            )
            for n in rows
        ],
    }


@router.post("/notifications/{notification_id}/read")
def mark_read(notification_id: int, actor=Depends(principal), db=Depends(session)):
    note = db.scalar(
        select(Notification).where(
            Notification.id == notification_id, Notification.user_id == actor.id
        )
    )
    require(note, "Notification not found", 404)
    if note.read_at is None:
        note.read_at = now()
        db.commit()
    return {"id": note.id, "read_at": note.read_at}


@router.post("/notifications/read-all")
def mark_all_read(actor=Depends(principal), db=Depends(session)):
    db.execute(
        update(Notification)
        .where(Notification.user_id == actor.id, Notification.read_at.is_(None))
        .values(read_at=now())
    )
    db.commit()
    return {"ok": True}
