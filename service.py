from db import connection

class NotFound(Exception):
    pass

class Conflict(Exception):
    pass

def list_tickets(priority: str | None = None):
    with connection() as conn:
        if priority is not None:
            rows = conn.execute(
                "SELECT * FROM tickets WHERE priority=? ORDER BY id DESC",
                (priority,),
            )
        else:
            rows = conn.execute("SELECT * FROM tickets ORDER BY id DESC")
        return [dict(r) for r in rows]

def create_ticket(title: str, priority: str = "normal"):
    with connection() as conn:
        cursor = conn.execute(
            "INSERT INTO tickets(title, priority) VALUES (?, ?)",
            (title, priority),
        )
        return dict(conn.execute("SELECT * FROM tickets WHERE id=?", (cursor.lastrowid,)).fetchone())

def get_ticket(ticket_id):
    with connection() as conn:
        row = conn.execute("SELECT * FROM tickets WHERE id=?", (ticket_id,)).fetchone()
        if not row:
            raise NotFound()
        return dict(row)

def update_ticket(ticket_id: int, title: str, priority: str = "normal"):
    with connection() as conn:
        if not conn.execute(
            "UPDATE tickets SET title=?, priority=? WHERE id=?",
            (title, priority, ticket_id),
        ).rowcount:
            raise NotFound()
        return dict(conn.execute("SELECT * FROM tickets WHERE id=?", (ticket_id,)).fetchone())

def close_ticket(ticket_id):
    with connection() as conn:
        cursor = conn.execute("UPDATE tickets SET status='closed' WHERE id=? AND status='open'", (ticket_id,))
        if not cursor.rowcount:
            if not conn.execute("SELECT 1 FROM tickets WHERE id=?", (ticket_id,)).fetchone():
                raise NotFound()
            raise Conflict()
        return dict(conn.execute("SELECT * FROM tickets WHERE id=?", (ticket_id,)).fetchone())

def delete_ticket(ticket_id):
    with connection() as conn:
        if not conn.execute("DELETE FROM tickets WHERE id=?", (ticket_id,)).rowcount:
            raise NotFound()
