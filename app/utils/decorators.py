"""Shared service policies with signature-preserving wrappers."""

from functools import wraps
from inspect import iscoroutinefunction
from time import perf_counter

from app.models import Audit
from app.utils.errors import require
from app.utils.logs import logger, request_id


def guarded(admin):
    def decorate(fn):
        def check(actor):
            require(actor and actor.active, "Sign in again", 401)
            if admin:
                require(actor.role == "ADMIN")

        @wraps(fn)
        def sync(db, actor, *args, **kwargs):
            check(actor)
            return fn(db, actor, *args, **kwargs)

        @wraps(fn)
        async def asynchronous(db, actor, *args, **kwargs):
            check(actor)
            return await fn(db, actor, *args, **kwargs)

        return asynchronous if iscoroutinefunction(fn) else sync

    return decorate


login_required = guarded(False)
admin_required = guarded(True)


def set_audit(
    db,
    *,
    action: str | None = None,
    entity_type: str | None = None,
    entity_id: int | None = None,
    entity: str | None = None,
    previous_value: dict | None = None,
    new_value: dict | None = None,
    reason: str | None = None,
):
    """Attach structured, secret-free audit metadata for the current DB transaction."""
    db.info["audit"] = {
        "action": action,
        "entity_type": entity_type,
        "entity_id": entity_id,
        "entity": entity,
        "previous_value": previous_value,
        "new_value": new_value,
        "reason": reason,
    }


def log_activity(fn):
    def record(db, actor, result):
        meta = db.info.pop("audit", {}) or {}
        if "priority" in result:
            default_type = "ticket"
        elif "tag" in result:
            default_type = "asset"
        elif "email" in result:
            default_type = "user"
        else:
            default_type = "system"
        entity = meta.get("entity") or str(
            result.get("code", result.get("tag", default_type))
        )
        db.add(
            Audit(
                actor_id=actor.id if actor else None,
                action=meta.get("action") or fn.__name__,
                entity=entity,
                entity_type=meta.get("entity_type") or default_type,
                entity_id=meta.get("entity_id") or result.get("id"),
                previous_value=meta.get("previous_value"),
                new_value=meta.get("new_value"),
                reason=meta.get("reason"),
                request_id=request_id.get(),
            )
        )
        db.flush()

    @wraps(fn)
    def sync(db, actor, *args, **kwargs):
        db.info.pop("audit", None)
        result = fn(db, actor, *args, **kwargs)
        record(db, actor, result)
        return result

    @wraps(fn)
    async def asynchronous(db, actor, *args, **kwargs):
        db.info.pop("audit", None)
        result = await fn(db, actor, *args, **kwargs)
        record(db, actor, result)
        return result

    return asynchronous if iscoroutinefunction(fn) else sync


def measure_execution_time(fn):
    @wraps(fn)
    def sync(*args, **kwargs):
        start = perf_counter()
        try:
            return fn(*args, **kwargs)
        finally:
            logger.debug("operation=%s seconds=%.4f", fn.__name__, perf_counter() - start)

    @wraps(fn)
    async def asynchronous(*args, **kwargs):
        start = perf_counter()
        try:
            return await fn(*args, **kwargs)
        finally:
            logger.debug("operation=%s seconds=%.4f", fn.__name__, perf_counter() - start)

    return asynchronous if iscoroutinefunction(fn) else sync
