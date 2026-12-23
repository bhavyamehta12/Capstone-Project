"""Scoped query helpers. Services own commit."""

from sqlalchemy import func, select

from app.models import User
from app.utils.errors import require


def fetch(db, model, identifier, *, lock=False):
    query = select(model).where(model.id == identifier)
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    row = db.scalar(query)
    require(row is not None, "Record not found", 404)
    return row


def person(db, email):
    return db.scalar(select(User).where(User.email == email.lower()))


def page(db, query, render, number=1, size=25):
    require(1 <= number <= 1000000 and 1 <= size <= 100, "Invalid pagination", 422)
    count = db.scalar(select(func.count()).select_from(query.order_by(None).subquery()))
    return dict(
        items=list(map(render, db.scalars(query.offset((number - 1) * size).limit(size)))),
        total=count,
        page=number,
    )


def current(row, version):
    require(
        row.version == version,
        "This record changed. Refresh and check the current owner before retrying.",
        409,
    )
    row.version += 1
