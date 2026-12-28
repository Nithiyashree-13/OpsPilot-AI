import sys

import chromadb

from app.agent.agent import Agent
from app.rag.answer import NO_ANSWER, answer
from app.rag.index import DB_DIR, get_collection, load_embedder, search
from app.tickets.models import Base, SessionLocal, engine


def main() -> None:
    user = sys.argv[1] if len(sys.argv) > 1 else "alice"
    Base.metadata.create_all(engine)
    collection = get_collection(chromadb.PersistentClient(path=DB_DIR))
    embed = load_embedder()

    def answer_fn(query: str) -> str:
        result = answer(query, search(collection, query, embed))
        if result["text"] == NO_ANSWER:
            return f"{NO_ANSWER} Ask me to create a ticket if you need help."
        if not result["cited_ok"]:
            return "I couldn't produce a properly cited answer. Ask me to create a ticket."
        links = "\n".join(f"[{n}] {u}" for n, u in enumerate(result["sources"], 1) if f"[{n}]" in result["text"])
        return f"{result['text']}\n\n{links}"

    with SessionLocal() as db:
        agent = Agent(user, db, answer_fn)
        print(f"OpsPilot AI ({user}). Type 'exit' to quit.")
        while (message := input("\nYou: ").strip()).lower() != "exit":
            if message:
                print(f"\nOpsPilot: {agent.handle(message)}")


if __name__ == "__main__":
    main()
