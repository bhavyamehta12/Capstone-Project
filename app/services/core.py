"""Transactional command boundary. Events are released only after commit."""

from app.services.events import publish
from app.utils.decorators import measure_execution_time
from app.utils.logs import logger


@measure_execution_time
def write(db, actor, command, *args):
    try:
        result = command(db, actor, *args)
        db.commit()
    except Exception:
        db.rollback()
        raise
    logger.info("committed=%s actor=%s", command.__name__, actor.id if actor else "-")
    try:
        if "priority" in result:
            kind = "ticket.changed"
        elif "tag" in result:
            kind = "asset.changed"
        elif "request_type" in result:
            kind = "asset.request"
        elif command.__name__ in ("sign_in", "sign_out", "change_password", "reset_password"):
            kind = "auth"
        else:
            kind = "account"
        publish(
            dict(
                type=kind,
                id=result.get("id"),
                version=result.get("version"),
                former=db.info.pop("former", None),
            )
        )
    except Exception:  # pylint: disable=broad-exception-caught
        # A failed transport must not turn a committed command into a failed response.
        logger.error("event_delivery_failed")
    return result
