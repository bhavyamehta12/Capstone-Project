"""Ticket detail must batch author reads even with distinct contributors."""
from uuid import uuid4

from sqlalchemy import event

from app.database import Session
from app.models import History, Ticket, TicketAttachment, TicketComment, User
from app.services.accounts import dummy, now
from app.services.ticket_queries import present
from test_tickets import report


def test_detail_query_budget(client):
    ticket_id = report(client)["id"]
    with Session() as db:
        ticket = db.get(Ticket, ticket_id)
        actor = db.get(User, ticket.created_by)
        connection = db.connection()

        def measure():
            selects = []
            def count(_conn, _cursor, sql, *_args):
                if sql.lstrip().upper().startswith("SELECT"):
                    selects.append(sql)
            db.info.pop("user_map", None)
            event.listen(connection, "before_cursor_execute", count)
            try:
                detail = present(db, ticket, now(), detail=True, actor=actor)
            finally:
                event.remove(connection, "before_cursor_execute", count)
            return len(selects), detail

        def add_contributions(number):
            def author_id(channel):
                key = uuid4().hex
                author = User(code=key, email=key + "@example.org",
                              name=f"{channel} contributor {number}",
                              role="IT_SUPPORT", password_hash=dummy)
                db.add(author)
                db.flush()
                identifier = author.id
                db.expunge(author)
                return identifier

            db.add(History(ticket_id=ticket_id, actor_id=author_id("history"),
                           message="Update", event="Note"))
            db.add(TicketComment(ticket_id=ticket_id, author_id=author_id("comment"),
                                 body="Update", comment_type="PUBLIC_COMMENT"))
            db.add(TicketAttachment(ticket_id=ticket_id, uploaded_by=author_id("file"),
                                    original_name="note.txt", stored_name=uuid4().hex,
                                    size_bytes=1, content_type="text/plain"))
            db.flush()

        add_contributions(0)
        baseline, _ = measure()
        for number in range(1, 12):
            add_contributions(number)
        expanded, detail = measure()
        assert len({row["author"] for row in detail["comments"]}) == 12
        assert len({row["uploaded_by"] for row in detail["attachments"]}) == 12
        assert len({row["actor"] for row in detail["history"]}) == 13
        assert expanded == baseline
        assert expanded <= 9
