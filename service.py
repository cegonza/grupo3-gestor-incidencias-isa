from db import connection

class NotFound(Exception):
    pass

class Conflict(Exception):
    pass

def list_tickets():
    with connection() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM tickets ORDER BY id DESC")]

def create_ticket(title):
    with connection() as conn:
        cursor = conn.execute("INSERT INTO tickets(title) VALUES (?)", (title,))
        return dict(conn.execute("SELECT * FROM tickets WHERE id=?", (cursor.lastrowid,)).fetchone())

def get_ticket(ticket_id):
    with connection() as conn:
        row = conn.execute("SELECT * FROM tickets WHERE id=?", (ticket_id,)).fetchone()
        if not row:
            raise NotFound()
        return dict(row)

def update_ticket(ticket_id, title):
    with connection() as conn:
        if not conn.execute("UPDATE tickets SET title=? WHERE id=?", (title, ticket_id)).rowcount:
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
