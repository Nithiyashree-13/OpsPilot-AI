import re
from pathlib import Path

import yaml


def split_front_matter(text: str) -> tuple[dict, str]:
    match = re.match(r"\A---\s*\n(.*?)\n---\s*\n", text, re.DOTALL)
    if not match:
        return {}, text
    return yaml.safe_load(match.group(1)) or {}, text[match.end():]


def clean_markdown(body: str) -> str:
    body = re.sub(r"<!--.*?-->", "", body, flags=re.DOTALL)
    body = re.sub(r"^_Original KB (number|product version):_.*$", "", body, flags=re.MULTILINE)
    # Screenshots: keep the description, drop the image
    body = re.sub(r':::image[^\n]*?alt-text="([^"]*)"[^\n]*', r"\1", body)
    body = re.sub(r":::image-end:::", "", body)
    body = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", body)
    # Included files are not loaded yet
    body = re.sub(r"\[!INCLUDE\s*\[[^\]]*\]\([^)]*\)\]", "", body, flags=re.IGNORECASE)
    body = re.sub(r"^\s*>\s*\[!div[^\]]*\]\s*$", "", body, flags=re.MULTILINE)
    body = re.sub(r"\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\]",
                  lambda m: m.group(1).title() + ":", body)
    # Links: keep the text, drop the address
    body = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", body)
    body = re.sub(r"^\s*>\s?", "", body, flags=re.MULTILINE)
    return re.sub(r"\n{3,}", "\n\n", body).strip()


def split_sections(body: str) -> list[tuple[str, str]]:
    """Return (heading path, text) pairs, ignoring '#' inside code blocks."""
    sections, path, lines, in_code = [], {}, [], False

    def flush():
        text = "\n".join(lines).strip()
        if text:
            sections.append((" > ".join(path[k] for k in sorted(path)), text))
        lines.clear()

    for line in body.splitlines():
        if line.lstrip().startswith("```"):
            in_code = not in_code
        heading = None if in_code else re.match(r"(#{1,4})\s+(.*)", line)
        if heading:
            flush()
            level = len(heading.group(1))
            path = {k: v for k, v in path.items() if k < level}
            path[level] = heading.group(2).strip()
        else:
            lines.append(line)
    flush()
    return sections


def split_long(text: str, max_chars: int) -> list[str]:
    """Group paragraphs up to max_chars; cut a paragraph only if it is too long."""
    pieces, current = [], ""
    for paragraph in text.split("\n\n"):
        if current and len(current) + len(paragraph) + 2 > max_chars:
            pieces.append(current)
            current = ""
        current = f"{current}\n\n{paragraph}" if current else paragraph
        while len(current) > max_chars:
            pieces.append(current[:max_chars])
            current = current[max_chars:]
    if current:
        pieces.append(current)
    return pieces


def chunk_article(path: Path, root: Path, commit: str, max_chars: int = 1200) -> list[dict]:
    meta, body = split_front_matter(path.read_text(encoding="utf-8-sig"))
    relative = path.relative_to(root).as_posix()
    chunks = []
    for heading, text in split_sections(clean_markdown(body)):
        for piece in split_long(text, max_chars):
            chunks.append({
                "id": f"{relative}#{len(chunks)}",
                "title": str(meta.get("title", path.stem)),
                "heading": heading,
                "text": piece,
                "applies_to": meta.get("appliesto", []),
                "updated": str(meta.get("ms.date", "")),
                "source_url": f"https://github.com/MicrosoftDocs/SupportArticles-docs/blob/{commit}/{relative}",
                "license": "CC BY 4.0",
            })
    return chunks
