"""Single-worker AssetDesk HTTP entry point."""

import asyncio
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.api import accounts, assets, health, live, notifications, reports, tickets
from app.config import settings
from app.services.sla_monitor import monitor_breaches
from app.services.rules import target
from app.utils.errors import DatabaseConnectionError, Problem
from app.utils.logs import logger, request_id


@asynccontextmanager
async def lifespan(application):
    try:
        for level in ("LOW", "MEDIUM", "HIGH", "CRITICAL"):
            target(level)
    except Problem:
        logger.critical("invalid_sla_configuration")
        raise
    logger.info("startup")
    stop = asyncio.Event()
    worker = asyncio.create_task(monitor_breaches(stop))
    try:
        yield
    finally:
        stop.set()
        await worker
        logger.info("shutdown")


app = FastAPI(
    title="AssetDesk",
    lifespan=lifespan,
    openapi_url=None if settings().APP_ENV == "prod" else "/openapi.json",
)
app.include_router(health.router)
app.include_router(accounts.router)


def error(status, message):
    if status >= 400:
        logger.warning("rejected status=%d", status)
    return JSONResponse(
        {"detail": message, "request_id": request_id.get()}, status_code=status
    )


@app.exception_handler(Problem)
async def expected(request: Request, exc: Problem):
    return error(exc.status, str(exc))


@app.exception_handler(RequestValidationError)
async def invalid(request: Request, exc: RequestValidationError):
    item = exc.errors()[0]
    field = ".".join(map(str, item["loc"][1:]))[:64]
    return error(422, f"{field or 'Request'}: {item['msg']}")


@app.exception_handler(SQLAlchemyError)
async def database_error(request: Request, exc: SQLAlchemyError):
    if isinstance(exc, IntegrityError):
        return error(409, "Conflicting or duplicate record. Refresh before retrying.")
    logger.error("database_error")
    failure = DatabaseConnectionError("Database unavailable")
    return error(failure.status, str(failure))


@app.middleware("http")
async def boundary(request: Request, call_next):
    request_id.set(uuid.uuid4().hex)
    origin = request.headers.get("origin")
    if (
        request.method not in ("GET", "HEAD", "OPTIONS")
        and origin is not None
        and "localhost" not in origin
        and "127.0.0.1" not in origin
    ):
        return error(403, "Untrusted browser origin")
    try:
        response = await call_next(request)
    except Exception as exc:  # pylint: disable=broad-exception-caught
        # The outer HTTP boundary must never disclose raw exceptions.
        logger.error("unexpected_error type=%s", type(exc).__name__)
        response = error(500, "Unexpected service error")
    response.headers.update(
        {
            "X-Request-ID": request_id.get(),
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
        }
    )
    return response


app.include_router(assets.router)
app.include_router(tickets.router)
app.include_router(live.router)
app.include_router(reports.router)
app.include_router(notifications.router)
