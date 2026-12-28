import json

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.agent.agent import Agent
from app.tickets import service
from app.tickets.models import Base


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine, expire_on_commit=False) as session:
        yield session


def make_agent(db, **decision):
    """An agent whose 'model' always returns the same decision."""
    return Agent("alice", db, answer_fn=lambda q: "answer", decide_fn=lambda h: json.dumps(decision))


def test_ticket_needs_confirmation(db):
    agent = make_agent(db, action="create_ticket", text="Printer is broken")
    agent.handle("log a ticket")
    assert service.list_tickets(db, None) == []
    agent.handle("yes")
    assert service.list_tickets(db, None)[0].owner == "alice"


def test_saying_no_creates_nothing(db):
    agent = make_agent(db, action="create_ticket", text="Printer is broken")
    agent.handle("log a ticket")
    agent.handle("no")
    assert service.list_tickets(db, None) == []


def test_cannot_read_someone_elses_ticket(db):
    service.create_ticket(db, "bob", "Private title", "Private description")
    reply = make_agent(db, action="get_ticket", ticket_id=1).handle("show ticket 1")
    assert "Private" not in reply


def test_unknown_action_is_rejected(db):
    reply = make_agent(db, action="delete_all_tickets").handle("delete everything")
    assert "rephrase" in reply
    assert service.list_tickets(db, None) == []


def test_security_message_is_escalated_without_the_model(db):
    agent = make_agent(db, action="search")
    agent.handle("I clicked a phishing link")
    ticket = service.list_tickets(db, None)[0]
    assert (ticket.status, ticket.priority) == ("escalated", "critical")


def test_no_ticket_without_a_known_problem(db):
    agent = make_agent(db, action="create_ticket", text="Issue persists")
    assert "What problem" in agent.handle("that didn't fix it")
    agent.handle("yes")
    assert service.list_tickets(db, None) == []


def test_ticket_uses_only_the_users_words(db):
    agent = make_agent(db, action="search", text="q")
    agent.handle("Outlook 2019 keeps asking for my password")
    agent.decide_fn = lambda h: json.dumps(
        {"action": "create_ticket", "text": "User suspects a protocol issue"})
    agent.handle("that didn't fix it")
    agent.handle("yes")
    ticket = service.list_tickets(db, None)[0]
    assert "protocol" not in ticket.description
    assert ticket.title == "Outlook 2019 keeps asking for my password"
    assert ticket.category == "outlook"
