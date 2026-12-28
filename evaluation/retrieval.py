import json
from pathlib import Path

import chromadb

from app.rag.index import DB_DIR, get_collection, load_embedder, search

QUESTIONS = Path("evaluation/questions.jsonl")


def article_path(url: str) -> str:
    """Turn a GitHub source URL into the article's path in the repository."""
    return url.split("/blob/", 1)[1].split("/", 1)[1]


def score(found: list[str], expected: list[str]) -> tuple[float, float]:
    """Return (recall, reciprocal rank) for one question."""
    recall = len(set(found) & set(expected)) / len(expected)
    rank = next((i for i, path in enumerate(found, 1) if path in expected), None)
    return recall, 1 / rank if rank else 0.0


def main() -> None:
    lines = QUESTIONS.read_text(encoding="utf-8-sig").splitlines()
    cases = [json.loads(line) for line in lines if line.strip()]
    collection = get_collection(chromadb.PersistentClient(path=DB_DIR))
    embed = load_embedder()
    recalls, ranks = [], []

    for case in cases:
        hits = search(collection, case["question"], embed, k=5, per_article=1)
        found = [article_path(hit["source_url"]) for hit in hits]
        recall, rank = score(found, case["expected"])
        recalls.append(recall)
        ranks.append(rank)
        print(f"{'HIT ' if rank else 'MISS'} recall={recall:.2f} rr={rank:.2f}  {case['question']}")

    print(f"\nQuestions: {len(cases)}")
    print(f"Recall@5: {sum(recalls) / len(cases):.2f}")
    print(f"MRR@5:    {sum(ranks) / len(cases):.2f}")


if __name__ == "__main__":
    main()
