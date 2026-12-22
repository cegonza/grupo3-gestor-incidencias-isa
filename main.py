import hmac
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Literal
from fastapi import FastAPI, Depends, HTTPException, Request, Response
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel, StringConstraints, ConfigDict
from db import migrate
import service

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("tickets")

@asynccontextmanager
async def lifespan(app):
    migrate()
    yield

app = FastAPI(title="Gestor de incidencias", lifespan=lifespan)
bearer = HTTPBearer(auto_error=False)

Priority = Literal["low", "normal", "high"]

class TicketIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=120)]
    priority: Priority = "normal"

class TicketOut(BaseModel):
    id: int
    title: str
    status: Literal["open", "closed"]
    priority: Priority

def role(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
    if credentials:
        for name, key in (("admin", "ADMIN_TOKEN"), ("reader", "READER_TOKEN")):
            secret = os.getenv(key, "")
            if secret and hmac.compare_digest(credentials.credentials.encode(), secret.encode()):
                return name
    raise HTTPException(401, "Credencial inválida", headers={"WWW-Authenticate": "Bearer"})

def admin(current: Annotated[str, Depends(role)]):
    if current != "admin":
        raise HTTPException(403, "Permiso insuficiente")
    return current

@app.exception_handler(service.NotFound)
async def missing(request: Request, exc):
    return JSONResponse(status_code=404, content={"detail": "Incidencia no encontrada"})

@app.exception_handler(service.Conflict)
async def conflict(request: Request, exc):
    return JSONResponse(status_code=409, content={"detail": "La incidencia ya está cerrada"})

@app.get("/", include_in_schema=False)
def home():
    return FileResponse(Path(__file__).parent / "static" / "index.html")

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/tickets", response_model=list[TicketOut], dependencies=[Depends(role)])
def list_tickets(priority: Priority | None = None):
    return service.list_tickets(priority)

@app.get("/tickets/{ticket_id}", response_model=TicketOut, dependencies=[Depends(role)])
def get_ticket(ticket_id: int):
    return service.get_ticket(ticket_id)

@app.post("/tickets", status_code=201, response_model=TicketOut, dependencies=[Depends(admin)])
def create_ticket(data: TicketIn):
    ticket = service.create_ticket(data.title, data.priority)
    log.info("ticket_created id=%s priority=%s", ticket["id"], ticket["priority"])
    return ticket

@app.put("/tickets/{ticket_id}", response_model=TicketOut, dependencies=[Depends(admin)])
def update_ticket(ticket_id: int, data: TicketIn):
    ticket = service.update_ticket(ticket_id, data.title, data.priority)
    log.info("ticket_updated id=%s priority=%s", ticket["id"], ticket["priority"])
    return ticket

@app.patch("/tickets/{ticket_id}/close", response_model=TicketOut, dependencies=[Depends(admin)])
def close_ticket(ticket_id: int):
    ticket = service.close_ticket(ticket_id)
    log.info("ticket_closed id=%s", ticket_id)
    return ticket

@app.delete("/tickets/{ticket_id}", status_code=204, dependencies=[Depends(admin)])
def delete_ticket(ticket_id: int):
    service.delete_ticket(ticket_id)
    return Response(status_code=204)
