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

def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}

def test_crud(client):
    r = client.post("/tickets", headers=ADMIN, json={"title": "Error de acceso"})
    assert r.status_code == 201
    ticket_id = r.json()["id"]
    assert client.get(f"/tickets/{ticket_id}", headers=READER).json()["status"] == "open"
    assert len(client.get("/tickets", headers=READER).json()) == 1
    assert client.put(f"/tickets/{ticket_id}", headers=ADMIN, json={"title":"Error corregido"}).status_code == 200
    assert client.patch(f"/tickets/{ticket_id}/close", headers=ADMIN).json()["status"] == "closed"
    assert client.patch(f"/tickets/{ticket_id}/close", headers=ADMIN).status_code == 409
    assert client.delete(f"/tickets/{ticket_id}", headers=ADMIN).status_code == 204
    assert client.get(f"/tickets/{ticket_id}", headers=READER).status_code == 404

def test_validation(client):
    assert client.post("/tickets", headers=ADMIN, json={"title":"  "}).status_code == 422
    assert client.post("/tickets", headers=ADMIN, json={"title":"Valid title", "status":"closed"}).status_code == 422

def test_permissions(client):
    assert client.get("/tickets").status_code == 401
    assert client.post("/tickets", headers=READER, json={"title":"New ticket"}).status_code == 403
    assert client.get("/tickets", headers=READER).status_code == 200

def test_missing(client):
    assert client.patch("/tickets/999/close", headers=ADMIN).status_code == 404

def test_text_literal(client):
    title = "O'Reilly; test"
    assert client.post("/tickets", headers=ADMIN, json={"title":title}).json()["title"] == title
    assert len(client.get("/tickets", headers=ADMIN).json()) == 1
