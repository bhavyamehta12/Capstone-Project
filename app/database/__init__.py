"""Per-process pool and short-lived units of work."""

import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings


class Base(DeclarativeBase):
    pass


engine = create_engine(
    settings().url,
    pool_pre_ping=True,
    hide_parameters=True,
    connect_args={
        "connect_timeout": 3,
        "options": os.getenv("PGOPTIONS", "") + " -c timezone=UTC",
    },
)
Session = sessionmaker(engine, expire_on_commit=False)


def session():
    with Session() as db:
        yield db
