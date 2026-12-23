"""Single-worker authenticated, post-commit invalidation channel."""

import asyncio
import json
from sqlalchemy import select

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.config import settings
from app.database import Session
from app.models import AssetRequest, Device, Ticket
from app.services.accounts import lookup
from app.services.assets import visible
from app.services.events import listeners
from app.services.tickets import scope
from app.utils.logs import logger

router = APIRouter()


def valid_ping(raw: str) -> bool:
    try:
        body = json.loads(raw)
    except ValueError:
        return False
    else:
        return body == {"type": "ping"}


def check(token, event):
    """Resolve identity afresh so logout and reassignment take effect before delivery."""
    with Session() as db:
        identity = lookup(db, token)
        if not identity:
            return None
        user = identity[0]
        kind = event["type"]
        if kind.startswith("ticket"):
            if not db.scalar(scope(user).where(Ticket.id == event["id"])):
                return {"type": "scope.changed"} if user.id == event.get("former") else {}
        elif kind == "asset.request":
            if user.role != "ADMIN" and not db.scalar(select(AssetRequest.id).where(AssetRequest.id == event["id"], AssetRequest.employee_id == user.id)):
                return {}
        elif kind.startswith("asset"):
            if not db.scalar(visible(db, user).where(Device.id == event["id"])):
                return {"type": "scope.changed"} if user.id == event.get("former") else {}
        elif kind == "account" and user.role != "ADMIN":
            return {}
        elif kind == "auth":
            return {}
        return {key: val for key, val in event.items() if key != "former"}


@router.websocket("/ws/events")
async def connect(ws: WebSocket):
    token = ws.cookies.get("desk", "")
    if ws.headers.get("origin") != settings().ORIGIN or not await asyncio.to_thread(
        check, token, {"type": "ready"}
    ):
        await ws.close(code=1008)
        return
    await ws.accept()
    queue = asyncio.Queue(maxsize=32)
    listeners.add(queue)
    incoming = asyncio.create_task(ws.receive_text())
    changes = asyncio.create_task(queue.get())
    faults = 0
    try:
        await ws.send_json({"type": "ready"})
        while True:
            done, _ = await asyncio.wait(
                [incoming, changes], timeout=25, return_when=asyncio.FIRST_COMPLETED
            )
            if incoming in done:
                raw = incoming.result()
                if len(raw) > 512:
                    await ws.close(code=1009)
                    return
                valid = valid_ping(raw)
                if not valid:
                    faults += 1
                    if faults >= 3:
                        await ws.close(code=1008)
                        return
                    await ws.send_json({"type": "error", "message": "Only ping is accepted"})
                incoming = asyncio.create_task(ws.receive_text())
                if not valid and changes not in done:
                    continue
            event = changes.result() if changes in done else {"type": "pong"}
            if changes in done:
                changes = asyncio.create_task(queue.get())
            payload = await asyncio.to_thread(check, token, event)
            if payload is None:
                await ws.close(code=1008)
                return
            if payload:
                await asyncio.wait_for(ws.send_json(payload), 5)
    except (WebSocketDisconnect, RuntimeError, TimeoutError, KeyError):
        logger.debug("disconnected")
    finally:
        listeners.discard(queue)
        for task in (incoming, changes):
            task.cancel()
        await asyncio.gather(incoming, changes, return_exceptions=True)
