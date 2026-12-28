import json
import re
from collections import Counter
from pathlib import Path

import chromadb

CHUNKS = Path("data/processed/chunks.jsonl")
DB_DIR = "data/chroma"
COLLECTION = "support_docs"
MODEL = "sentence-transformers/all-MiniLM-L6-v2"


def load_embedder():
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(MODEL)
    return lambda texts: model.encode(texts, normalize_embeddings=True).tolist()


def get_collection(client):
    return client.get_or_create_collection(COLLECTION, metadata={"hnsw:space": "cosine"})


def index_chunks(collection, chunks: list[dict], embed, batch_size: int = 256) -> None:
    for start in range(0, len(chunks), batch_size):
        batch = chunks[start:start + batch_size]
        texts = [f"{c['title']}\n{c['heading']}\n{c['text']}" for c in batch]
        collection.upsert(
            ids=[c["id"] for c in batch],
            documents=[c["text"] for c in batch],
            embeddings=embed(texts),
            metadatas=[{
                "title": c["title"],
                "heading": c["heading"],
                "source_url": c["source_url"],
                "updated": c["updated"],
                "applies_to": ", ".join(map(str, c["applies_to"] or [])),
            } for c in batch],
        )
        print(f"Indexed {start + len(batch)}/{len(chunks)}")


def is_outdated(applies_to: str) -> bool:
    """True if every Outlook version listed is 2013 or older."""
    versions = [v for v in applies_to.split(", ") if "Outlook" in v]
    return bool(versions) and all(re.search(r"\b(2003|2007|2010|2013)\b", v) for v in versions)


def search(collection, question: str, embed, k: int = 5, per_article: int = 2) -> list[dict]:
    # Fetch extra candidates, because some will be filtered out
    result = collection.query(query_embeddings=embed([question]), n_results=k * 10)
    hits, seen = [], Counter()
    for text, meta, distance in zip(
        result["documents"][0], result["metadatas"][0], result["distances"][0]
    ):
        url = meta["source_url"]
        if is_outdated(meta["applies_to"]) or seen[url] >= per_article:
            continue
        seen[url] += 1
        hits.append({"text": text, "distance": distance, **meta})
        if len(hits) == k:
            break
    return hits


def main() -> None:
    with CHUNKS.open(encoding="utf-8") as file:
        chunks = [json.loads(line) for line in file]
    client = chromadb.PersistentClient(path=DB_DIR)
    index_chunks(get_collection(client), chunks, load_embedder())


if __name__ == "__main__":
    main()
