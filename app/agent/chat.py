import sys

from app.agent.agent import Agent
from app.agent.answering import build_answer_fn
from app.tickets.models import Base, SessionLocal, engine


def main() -> None:
    user = sys.argv[1] if len(sys.argv) > 1 else "alice"
    Base.metadata.create_all(engine)
    answer_fn = build_answer_fn()

    with SessionLocal() as db:
        agent = Agent(user, db, answer_fn)
        print(f"OpsPilot AI ({user}). Type 'exit' to quit.")
        while (message := input("\nYou: ").strip()).lower() != "exit":
            if message:
                print(f"\nOpsPilot: {agent.handle(message)}")


if __name__ == "__main__":
    main()
