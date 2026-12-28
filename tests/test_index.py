import chromadb

from app.rag.index import get_collection, index_chunks, is_outdated, search


def fake_embed(texts):
    """Tiny stand-in for the real model, so the test is fast and offline."""
    return [[1.0, 0.0] if "password" in t.lower() else [0.0, 1.0] for t in texts]


def make_chunk(chunk_id, text):
    return {"id": chunk_id, "title": "T", "heading": "H", "text": text,
            "source_url": "https://example.com", "updated": "", "applies_to": []}


def test_index_and_search(tmp_path):
    collection = get_collection(chromadb.PersistentClient(path=str(tmp_path)))
    chunks = [make_chunk("a", "Reset your password"), make_chunk("b", "Printer is offline")]

    index_chunks(collection, chunks, fake_embed)
    index_chunks(collection, chunks, fake_embed)  # running twice must not duplicate

    assert collection.count() == 2
    assert search(collection, "password problem", fake_embed, k=1)[0]["text"] == "Reset your password"


def test_is_outdated():
    assert is_outdated("Outlook 2013, Office Outlook 2007, Exchange Online")
    assert not is_outdated("Outlook 2013, Outlook for Microsoft 365")
    assert not is_outdated("Windows 11")
    assert not is_outdated("")
