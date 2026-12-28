from app.rag.parser import chunk_article, clean_markdown, split_long, split_sections

SAMPLE = """---
title: Password prompt
appliesto:
  - Outlook 2013
ms.date: 01/30/2024
---

# Password prompt

## Symptoms

You are [prompted](https://example.com) repeatedly.

## Resolution

> [!NOTE]
> Newer versions are not affected.

:::image type="content" source="media/a.png" alt-text="Screenshot of the Security tab.":::
"""


def test_chunk_article_keeps_metadata_and_headings(tmp_path):
    file = tmp_path / "a.md"
    file.write_text(SAMPLE, encoding="utf-8")

    chunks = chunk_article(file, tmp_path, "abc123")

    assert [c["heading"] for c in chunks] == [
        "Password prompt > Symptoms",
        "Password prompt > Resolution",
    ]
    assert chunks[0]["text"] == "You are prompted repeatedly."
    assert chunks[0]["applies_to"] == ["Outlook 2013"]
    assert chunks[0]["source_url"].endswith("/abc123/a.md")
    assert "Note:" in chunks[1]["text"]
    assert "Screenshot of the Security tab." in chunks[1]["text"]
    assert "media/a.png" not in chunks[1]["text"]


def test_hash_inside_code_block_is_not_a_heading():
    sections = split_sections("## Fix\n\n```powershell\n# comment\n```")
    assert len(sections) == 1


def test_split_long_respects_limit():
    assert all(len(p) <= 50 for p in split_long("x" * 120 + "\n\nshort", 50))


def test_clean_removes_include():
    assert clean_markdown("A [!INCLUDE [x](../includes/x.md)] B") == "A  B"

def test_clean_removes_original_kb_line():
    text = "_Original KB number:_ &nbsp; 123\n\nReal content"
    assert clean_markdown(text) == "Real content"