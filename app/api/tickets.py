from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.tickets import service
from app.tickets.models import Ticket, get_db

router = APIRouter(prefix="/tickets", tags=["tickets"])
SUPPORT_USERS = {"support"}


# DEVELOPMENT ONLY: anyone can send any name. Replace with real authentication.
def current_user(x_user_id: Annotated[str, Header(min_length=1)]) -> str:
    return x_user_id


User = Annotated[str, Depends(current_user)]
Db = Annotated[Session, Depends(get_db)]


class TicketCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: str = Field(min_length=5, max_length=100)
    description: str = Field(min_length=10, max_length=2000)


class StatusUpdate(BaseModel):
    status: Literal["open", "in_progress", "escalated", "resolved"]


class TicketOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    owner: str
    title: str
    description: str
    category: str
    priority: str
    status: str
    created_at: datetime


def get_visible(db: Session, ticket_id: int, user: str) -> Ticket:
    ticket = db.get(Ticket, ticket_id)
    # Same answer for "missing" and "not yours", so ticket numbers leak nothing
    if ticket is None or (ticket.owner != user and user not in SUPPORT_USERS):
        raise HTTPException(404, "Ticket not found")
    return ticket


@router.post("", response_model=TicketOut, status_code=201)
def create(body: TicketCreate, user: User, db: Db):
    return service.create_ticket(db, user, body.title, body.description)


@router.get("", response_model=list[TicketOut])
def list_all(user: User, db: Db):
    return service.list_tickets(db, None if user in SUPPORT_USERS else user)


@router.get("/{ticket_id}", response_model=TicketOut)
def read(ticket_id: int, user: User, db: Db):
    return get_visible(db, ticket_id, user)


@router.patch("/{ticket_id}/status", response_model=TicketOut)
def update_status(ticket_id: int, body: StatusUpdate, user: User, db: Db):
    ticket = get_visible(db, ticket_id, user)
    # Employees may only escalate their own ticket
    if user not in SUPPORT_USERS and body.status != "escalated":
        raise HTTPException(403, "Only support can set this status")
    ticket.status = body.status
    db.commit()
    return ticket
