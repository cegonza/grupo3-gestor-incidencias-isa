import sqlite3
import pytest
from fastapi.testclient import TestClient
from main import app

ADMIN = {"Authorization": "Bearer test-admin"}
READER = {"Authorization": "Bearer test-reader"}

@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("ADMIN_TOKEN", "test-admin")
    monkeypatch.setenv("READER_TOKEN", "test-reader")
    with TestClient(app) as c:
        yield c

# --- Pruebas base preservadas (regresión v1) ---

def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}

def test_crud(client):
    r = client.post("/tickets", headers=ADMIN, json={"title": "Error de acceso"})
    assert r.status_code == 201
    ticket_id = r.json()["id"]
    assert client.get(f"/tickets/{ticket_id}", headers=READER).json()["status"] == "open"
    assert len(client.get("/tickets", headers=READER).json()) == 1
    assert client.put(f"/tickets/{ticket_id}", headers=ADMIN, json={"title": "Error corregido"}).status_code == 200
    assert client.patch(f"/tickets/{ticket_id}/close", headers=ADMIN).json()["status"] == "closed"
    assert client.patch(f"/tickets/{ticket_id}/close", headers=ADMIN).status_code == 409
    assert client.delete(f"/tickets/{ticket_id}", headers=ADMIN).status_code == 204
    assert client.get(f"/tickets/{ticket_id}", headers=READER).status_code == 404

def test_validation(client):
    assert client.post("/tickets", headers=ADMIN, json={"title": "  "}).status_code == 422
    assert client.post("/tickets", headers=ADMIN, json={"title": "Valid title", "status": "closed"}).status_code == 422

def test_permissions(client):
    assert client.get("/tickets").status_code == 401
    assert client.post("/tickets", headers=READER, json={"title": "New ticket"}).status_code == 403
    assert client.get("/tickets", headers=READER).status_code == 200

def test_missing(client):
    assert client.patch("/tickets/999/close", headers=ADMIN).status_code == 404

def test_text_literal(client):
    title = "O'Reilly; test"
    assert client.post("/tickets", headers=ADMIN, json={"title": title}).json()["title"] == title
    assert len(client.get("/tickets", headers=ADMIN).json()) == 1

# --- Pruebas HU-03 (Matriz_Pruebas.csv: T01 a T09) ---

def test_t01_create_priority_high_and_default_normal(client):
    r_high = client.post("/tickets", headers=ADMIN, json={"title": "Error de acceso", "priority": "high"})
    assert r_high.status_code == 201
    body_high = r_high.json()
    assert body_high["priority"] == "high"
    assert body_high["status"] == "open"

    r_default = client.post("/tickets", headers=ADMIN, json={"title": "Impresora sin papel"})
    assert r_default.status_code == 201
    assert r_default.json()["priority"] == "normal"

def test_t02_invalid_priority_rejected_422(client):
    before = client.get("/tickets", headers=ADMIN).json()
    assert client.post("/tickets", headers=ADMIN, json={"title": "Problema", "priority": "urgente"}).status_code == 422
    assert client.get("/tickets?priority=urgente", headers=ADMIN).status_code == 422
    assert client.get("/tickets?priority=urgente", headers=READER).status_code == 422
    after = client.get("/tickets", headers=ADMIN).json()
    assert after == before

def test_t03_filter_by_priority_returns_only_matches(client):
    client.post("/tickets", headers=ADMIN, json={"title": "Caida de servidor", "priority": "high"})
    client.post("/tickets", headers=ADMIN, json={"title": "Consulta general", "priority": "normal"})
    client.post("/tickets", headers=ADMIN, json={"title": "Cambio de cable", "priority": "low"})

    r_high = client.get("/tickets?priority=high", headers=READER)
    assert r_high.status_code == 200
    items = r_high.json()
    assert len(items) == 1
    assert all(t["priority"] == "high" for t in items)
    assert items[0]["title"] == "Caida de servidor"

    assert len(client.get("/tickets", headers=READER).json()) == 3

def test_t04_migration_v1_to_v2_preserves_data_and_is_idempotent(tmp_path, monkeypatch):
    db_file = tmp_path / "legacy_v1.db"
    conn = sqlite3.connect(db_file)
    with conn:
        conn.execute("CREATE TABLE schema_version (version INTEGER PRIMARY KEY)")
        conn.execute("""CREATE TABLE tickets (
            id INTEGER PRIMARY KEY, title TEXT NOT NULL CHECK(length(title) BETWEEN 3 AND 120),
            status TEXT NOT NULL DEFAULT 'open' CHECK(status IN ('open','closed'))
        )""")
        conn.execute("INSERT INTO schema_version VALUES (1)")
        conn.execute("INSERT INTO tickets(id, title, status) VALUES (7, 'Ticket legado v1', 'open')")
    conn.close()

    monkeypatch.setenv("DB_PATH", str(db_file))
    monkeypatch.setenv("ADMIN_TOKEN", "test-admin")
    monkeypatch.setenv("READER_TOKEN", "test-reader")

    # Primer arranque: aplica migración v2 conservando ID y título con priority=normal
    with TestClient(app) as c1:
        r1 = c1.get("/tickets/7", headers=READER)
        assert r1.status_code == 200
        assert r1.json() == {"id": 7, "title": "Ticket legado v1", "status": "open", "priority": "normal"}

    # Segundo arranque: verifica idempotencia (sin duplicar ALTER ni versión 2)
    with TestClient(app) as c2:
        r2 = c2.get("/tickets/7", headers=READER)
        assert r2.status_code == 200
        assert r2.json() == {"id": 7, "title": "Ticket legado v1", "status": "open", "priority": "normal"}

    conn = sqlite3.connect(db_file)
    versions = [row[0] for row in conn.execute("SELECT version FROM schema_version ORDER BY version").fetchall()]
    conn.close()
    assert versions == [1, 2]

def test_t05_reader_cannot_write_and_list_unchanged(client):
    created = client.post("/tickets", headers=ADMIN, json={"title": "Base existente", "priority": "normal"}).json()
    before = client.get("/tickets", headers=READER).json()

    assert client.post("/tickets", headers=READER, json={"title": "Intento lector", "priority": "high"}).status_code == 403
    assert client.put(f"/tickets/{created['id']}", headers=READER, json={"title": "Editado", "priority": "high"}).status_code == 403
    assert client.patch(f"/tickets/{created['id']}/close", headers=READER).status_code == 403
    assert client.delete(f"/tickets/{created['id']}", headers=READER).status_code == 403

    after = client.get("/tickets", headers=READER).json()
    assert after == before

def test_t06_close_twice_returns_200_then_409(client):
    ticket_id = client.post("/tickets", headers=ADMIN, json={"title": "Ticket para cierre", "priority": "high"}).json()["id"]
    first = client.patch(f"/tickets/{ticket_id}/close", headers=ADMIN)
    assert first.status_code == 200
    assert first.json()["status"] == "closed"
    second = client.patch(f"/tickets/{ticket_id}/close", headers=ADMIN)
    assert second.status_code == 409

def test_t07_update_priority_low_to_high_persists(client):
    ticket_id = client.post("/tickets", headers=ADMIN, json={"title": "Error de acceso", "priority": "low"}).json()["id"]
    updated = client.put(f"/tickets/{ticket_id}", headers=ADMIN, json={"title": "Error de acceso", "priority": "high"})
    assert updated.status_code == 200
    assert updated.json()["priority"] == "high"

    fetched = client.get(f"/tickets/{ticket_id}", headers=READER)
    assert fetched.status_code == 200
    assert fetched.json()["priority"] == "high"

def test_t08_frontend_contains_priority_controls_and_safe_dom(client):
    r = client.get("/")
    assert r.status_code == 200
    html = r.text
    assert 'id="priority"' in html
    assert 'id="filterPriority"' in html
    assert "URLSearchParams" in html
    assert "No hay incidencias" in html
    assert "textContent" in html
    assert "innerHTML" not in html

def test_t09_access_without_token_returns_401(client):
    assert client.get("/tickets").status_code == 401
    assert client.get("/tickets?priority=high").status_code == 401
    assert client.post("/tickets", json={"title": "Sin sesion", "priority": "high"}).status_code == 401
    assert client.get("/tickets", headers={"Authorization": "Bearer token-invalido"}).status_code == 401
