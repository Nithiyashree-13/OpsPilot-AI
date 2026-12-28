import json
import re
from typing import Literal

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.rag.answer import MODEL, OLLAMA_URL
from app.tickets import service
from app.tickets.models import Ticket

SYSTEM_PROMPT = """You route IT support messages. Choose exactly one action.
search: an IT problem or how-to question. Put a standalone search query in "text",
  including details from earlier messages such as app and version.
ask: the message is too vague to search. Put ONE short follow-up question in "text".
create_ticket: the user asks for a ticket, or says the suggested fix did not work.
  Put a short description of the problem in "text".
get_ticket: the user asks about an existing ticket. Set "ticket_id".
escalate: the user asks for a human. Put a short description of the problem in "text"."""


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["search", "ask", "create_ticket", "get_ticket", "escalate"]
    text: str = Field(default="", max_length=1000)
    ticket_id: int | None = None


def ollama_decide(history: list[dict]) -> str:
    response = httpx.post(OLLAMA_URL, timeout=600, json={
        "model": MODEL,
        "stream": False,
        "think": False,
        "format": Decision.model_json_schema(),
        "options": {"temperature": 0, "num_ctx": 4096},
        "messages": [{"role": "system", "content": SYSTEM_PROMPT}, *history],
    })
    response.raise_for_status()
    return response.json()["message"]["content"]


NO_CONTEXT = re.compile(r"^(that|this|it) (still )?(didn'?t|did not|doesn'?t|does not) (fix|help|work)")


class Agent:
    """The model only proposes an action. This class decides what really happens."""

    def __init__(self, user: str, db, answer_fn, decide_fn=ollama_decide):
        self.user = user  # set by the program, never by the model
        self.db = db
        self.answer_fn = answer_fn
        self.decide_fn = decide_fn
        self.history: list[dict] = []
        self.pending: str | None = None  # ticket waiting for confirmation
        self.said: list[str] = []  # the user's own words since the last ticket
        self.log: list[dict] = []

    def handle(self, message: str) -> str:
        message = message.strip()[:2000]
        if message.lower() not in {"yes", "y", "no", "n"}:
            self.said = [*self.said, message][-5:]
        reply = self._route(message)
        self.history += [{"role": "user", "content": message},
                         {"role": "assistant", "content": reply}]
        self.history = self.history[-8:]
        return reply

    def _route(self, message: str) -> str:
        if self.pending:
            description, self.pending = self.pending, None
            if message.lower() in {"yes", "y"}:
                ticket = self._create(description)
                return f"Created ticket {ticket.id} ({ticket.priority} priority)."
            if message.lower() in {"no", "n"}:
                return "OK, no ticket was created."

        # Security incidents do not wait for the model
        if service.classify(message) == "security":
            ticket = self._create(message)
            self._escalate(ticket)
            return (f"This may be a security incident. I escalated it as ticket {ticket.id}. "
                    "Contact IT support now.")

        # "That didn't fix it" means nothing if we never discussed a problem
        if not self.history and NO_CONTEXT.match(message.lower().replace("\u2019", "'")):
            return "What problem are you having? Tell me the app, version and any error."

        try:
            decision = Decision.model_validate_json(self.decide_fn(
                [*self.history, {"role": "user", "content": message}]))
        except (ValidationError, json.JSONDecodeError):
            return "Sorry, I didn't understand that. Could you rephrase it?"
        self.log.append({"user": self.user, **decision.model_dump()})
        text = decision.text.strip() or message

        if decision.action == "search":
            return self.answer_fn(text)
        if decision.action == "ask":
            return text
        if decision.action == "create_ticket":
            self.pending = self._draft()
            return f"Shall I create this ticket with your words?\n\n{self.pending}\n\n(yes/no)"
        if decision.action == "get_ticket":
            self.said = self.said[:-1]  # a status question is not part of a problem
            ticket = self.db.get(Ticket, decision.ticket_id) if decision.ticket_id else None
            if ticket is None or ticket.owner != self.user:
                return "I couldn't find that ticket among yours."
            return f"Ticket {ticket.id}: {ticket.title} - {ticket.status}, {ticket.priority} priority."
        ticket = self._create(self._draft())
        self._escalate(ticket)
        return f"I escalated this to IT support as ticket {ticket.id}."

    def _draft(self) -> str:
        """Ticket text comes only from the user, so the model cannot add claims."""
        return "\n".join(self.said)

    def _create(self, description: str) -> Ticket:
        title = max(description.split("\n"), key=len)[:100]
        self.said = []
        return service.create_ticket(self.db, self.user, title, description)

    def _escalate(self, ticket: Ticket) -> None:
        ticket.status = "escalated"
        self.db.commit()
