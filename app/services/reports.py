"""SQL aggregates, streaming CSV and bounded external service check."""

import csv
import io
from datetime import datetime, time, timedelta, timezone

import requests
from sqlalchemy import func, select

from app.models import Device, Ticket
from app.services.rules import sla
from app.services.tickets import deadline, scope
from app.utils.errors import require
from app.utils.logs import logger


def network_status():
    try:
        response = requests.get(
            "https://www.cloudflarestatus.com/api/v2/status.json",
            timeout=(3, 6),
            allow_redirects=False,
        )
        response.raise_for_status()
        data = response.json()["status"]
        if (
            data["indicator"] not in ("none", "minor", "major", "critical", "maintenance")
            or not isinstance(data["description"], str)
            or not data["description"].strip()
        ):
            raise ValueError()
        return dict(
            available=True, description=data["description"][:160], indicator=data["indicator"]
        )
    except requests.Timeout:
        reason = "Timed out"
    except requests.ConnectionError:
        reason = "Connection unavailable"
    except requests.HTTPError:
        reason = "HTTP error"
    except (ValueError, KeyError, TypeError):
        reason = "Invalid response"
    except requests.RequestException:
        reason = "Provider unavailable"
    logger.error("provider_error reason=%s", reason)
    return dict(available=False, description=reason)


def cohort(actor, kind, start, end):
    require(actor.role == "ADMIN")
    require(not (start and end and start > end), "Start must precede end", 422)
    inventory = kind == "assets"
    stmt = select(Device) if inventory else scope(actor)
    date_column = Device.purchased if inventory else Ticket.created_at

    def bound(d):
        return (
            d
            if inventory
            else datetime.combine(d, time.min, timezone(timedelta(hours=5, minutes=30)))
        )

    if start:
        stmt = stmt.where(date_column >= bound(start))
    if end and end != end.max:
        stmt = stmt.where(date_column < bound(end) + timedelta(days=1))
    return stmt


def aggregate(db, stmt, kind, clock):
    rows = stmt.subquery()

    def grouped(key):
        col = rows.c[key]
        return dict(db.execute(select(col, func.count()).group_by(col)).all())

    data = {
        "total": db.scalar(select(func.count()).select_from(rows)),
        "status": grouped("status"),
    }
    if kind == "assets":
        return dict(**data, types=grouped("kind"), conditions=grouped("condition"))
    data.update(priority=grouped("priority"), category=grouped("category"))
    eligible = Ticket.id.in_(stmt.with_only_columns(Ticket.id))

    def count(*conditions):
        return db.scalar(select(func.count(Ticket.id)).where(eligible, *conditions))

    active_cond = Ticket.status.in_(
        ("OPEN", "ASSIGNED", "IN_PROGRESS", "WAITING_FOR_USER", "REOPENED")
    )
    active_tickets = db.scalars(stmt.where(active_cond)).all()
    warning_count = sum(1 for t in active_tickets if sla(t, clock)["warning"])
    data.update(
        breached=count(
            Ticket.status != "CANCELLED",
            func.coalesce(Ticket.resolved_at, clock) > deadline,
        ),
        overdue=count(active_cond, deadline < clock),
        warning=warning_count,
        resolved=count(Ticket.resolved_at.is_not(None)),
        cancelled=count(Ticket.status == "CANCELLED"),
        average_seconds=db.scalar(
            select(
                func.avg(func.extract("epoch", Ticket.resolved_at - Ticket.created_at))
            ).where(eligible, Ticket.resolved_at.is_not(None))
        ),
    )
    day = func.date(func.timezone("Asia/Kolkata", rows.c.created_at))
    volume = select(day, func.count()).group_by(day).order_by(day)
    data["volume"] = {d.isoformat(): n for d, n in db.execute(volume)}
    if data["average_seconds"] is not None:
        data["average_seconds"] = float(data["average_seconds"])
    return data


def safe(value):
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def stream(db, stmt, kind, clock):
    output = io.StringIO()

    def line(values):
        output.seek(0)
        output.truncate()
        csv.writer(output).writerow(map(safe, values))
        return output.getvalue()

    asset = kind == "assets"
    fields = (
        [
            "tag",
            "kind",
            "brand",
            "model",
            "serial",
            "purchased",
            "vendor",
            "purchase_cost",
            "location",
            "department",
            "condition",
            "status",
        ]
        if asset
        else ["code", "title", "priority", "category", "status", "created_at", "resolved_at"]
    )
    yield line(fields + ([] if asset else ["duration_seconds", "sla_status"]))
    cursor = db.scalars(stmt.execution_options(yield_per=200))
    try:
        for row in cursor:
            values = [getattr(row, key) for key in fields]
            if not asset:
                metrics = sla(row, clock)
                values.extend([metrics["duration_seconds"], metrics["sla_status"]])
            yield line(values)
    finally:
        cursor.close()
