import json
import subprocess
from pathlib import Path

from app.rag.parser import chunk_article

ROOT = Path("data/raw/support-docs")
OUTPUT = Path("data/processed/chunks.jsonl")
FOLDERS = ["Outlook", "Teams", "support/windows-client"]


def main() -> None:
    commit = subprocess.check_output(
        ["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True
    ).strip()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    articles = total = 0
    failed = []

    with OUTPUT.open("w", encoding="utf-8") as out:
        for folder in FOLDERS:
            for path in sorted((ROOT / folder).rglob("*.md")):
                if not path.is_file() or "includes" in path.parts:
                    continue
                try:
                    chunks = chunk_article(path, ROOT, commit)
                except Exception as error:
                    failed.append(f"{path}: {type(error).__name__}")
                    continue
                for chunk in chunks:
                    out.write(json.dumps(chunk, ensure_ascii=False, default=str) + "\n")
                articles += 1
                total += len(chunks)

    print(f"Articles: {articles}  Chunks: {total}  Failed: {len(failed)}")
    for line in failed[:10]:
        print(" ", line)


if __name__ == "__main__":
    main()
