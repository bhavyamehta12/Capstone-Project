"""Record workflow history and enforce transition preconditions."""

from app.models import History
from app.utils.errors import InvalidStatusTransitionError


def history(db, t, actor, clock, event, message, *, previous_value=None, new_value=None, reason=None):
    db.add(
        History(
            ticket_id=t.id,
            actor_id=actor.id,
            created_at=clock,
            event=event,
            message=message,
            previous_value=previous_value,
            new_value=new_value,
            reason=reason,
        )
    )
    db.flush()


def valid(test, msg="That action is unavailable at this stage. Refresh the ticket."):
    if not test:
        raise InvalidStatusTransitionError(msg)
