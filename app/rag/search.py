import sys

import chromadb

from app.rag.index import DB_DIR, get_collection, load_embedder, search


def main() -> None:
    question = " ".join(sys.argv[1:])
    if not question:
        sys.exit('Usage: python -m app.rag.search "your question"')
    collection = get_collection(chromadb.PersistentClient(path=DB_DIR))
    for number, hit in enumerate(search(collection, question, load_embedder()), 1):
        print(f"\n[{number}] distance={hit['distance']:.3f} updated={hit['updated']}")
        print(f"{hit['heading']}\nApplies to: {hit['applies_to']}\n{hit['source_url']}")
        print(hit["text"][:300])


if __name__ == "__main__":
    main()
