import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.tickets.models import Ticket

CATEGORIES = {
    "security": r"phishing|malware|virus|hacked|stolen|ransomware",
    "outlook": r"outlook|e-?mail|mailbox",
    "teams": r"teams|meeting",
    "network": r"wi-?fi|vpn|network|internet",
    "windows": r"windows|laptop|blue screen|printer",
}


def classify(text: str) -> str:
    for category, pattern in CATEGORIES.items():
        if re.search(rf"\b({pattern})\b", text, re.IGNORECASE):
            return category
    return "other"


def prioritize(text: str) -> str:
    """Fixed rules, so every priority can be explained."""
    if classify(text) == "security":
        return "critical"
    if re.search(r"\b(everyone|whole team|can'?t work|cannot work)\b", text, re.IGNORECASE):
        return "high"
    if re.search(r"\b(how do i|how to)\b", text, re.IGNORECASE):
        return "low"
    return "medium"


def create_ticket(db: Session, owner: str, title: str, description: str) -> Ticket:
    text = f"{title} {description}".replace("\u2019", "'")
    ticket = Ticket(owner=owner, title=title, description=description,
                    category=classify(text), priority=prioritize(text))
    db.add(ticket)
    db.commit()
    return ticket


def list_tickets(db: Session, owner: str | None) -> list[Ticket]:
    query = select(Ticket).order_by(Ticket.id)
    if owner is not None:
        query = query.where(Ticket.owner == owner)
    return list(db.scalars(query))
