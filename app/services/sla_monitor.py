"""Deliver overdue notifications independently of dashboard traffic."""

import asyncio

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.database import Session
from app.models import Ticket
from app.services.accounts import now
from app.services.notifications import notify_sla_breaches
from app.services.tickets import ACTIVE_STATUSES, deadline
from app.utils.logs import logger


def scan_breaches(clock):
    with Session.begin() as db:
        tickets = db.scalars(
            select(Ticket)
            .where(
                Ticket.status.in_(ACTIVE_STATUSES),
                Ticket.sla_breach_notified_at.is_(None),
                deadline < clock,
            )
            .order_by(Ticket.id)
            .with_for_update(skip_locked=True)
        ).all()
        notify_sla_breaches(db, tickets, clock)


async def monitor_breaches(stop):
    while not stop.is_set():
        try:
            await asyncio.to_thread(scan_breaches, now())
        except SQLAlchemyError:
            logger.exception("sla_scan_failed")
        try:
            await asyncio.wait_for(stop.wait(), timeout=60)
        except TimeoutError:
            pass
