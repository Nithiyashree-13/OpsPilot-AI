import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.tickets.models import Base, get_db

ALICE, BOB, SUPPORT = ({"X-User-Id": name} for name in ("alice", "bob", "support"))
TICKET = {"title": "Outlook problem", "description": "Outlook keeps asking for my password"}


@pytest.fixture
def client(tmp_path):
    """Each test gets its own empty database."""
    engine = create_engine(f"sqlite:///{tmp_path}/t.db", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    factory = sessionmaker(engine, expire_on_commit=False)

    def override():
        with factory() as session:
            yield session

    app.dependency_overrides[get_db] = override
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_create_classifies_ticket(client):
    response = client.post("/tickets", json=TICKET, headers=ALICE)
    assert response.status_code == 201
    assert response.json()["category"] == "outlook"
    assert response.json()["priority"] == "medium"


def test_security_is_critical(client):
    body = {"title": "Strange email", "description": "I clicked a phishing link"}
    assert client.post("/tickets", json=body, headers=ALICE).json()["priority"] == "critical"


def test_other_user_cannot_see_ticket(client):
    client.post("/tickets", json=TICKET, headers=ALICE)
    assert client.get("/tickets/1", headers=BOB).status_code == 404
    assert client.get("/tickets", headers=BOB).json() == []


def test_only_support_can_resolve(client):
    client.post("/tickets", json=TICKET, headers=ALICE)
    body = {"status": "resolved"}
    assert client.patch("/tickets/1/status", json=body, headers=ALICE).status_code == 403
    assert client.patch("/tickets/1/status", json=body, headers=SUPPORT).status_code == 200


def test_owner_cannot_be_set_in_body(client):
    response = client.post("/tickets", json={**TICKET, "owner": "bob"}, headers=ALICE)
    assert response.status_code == 422
