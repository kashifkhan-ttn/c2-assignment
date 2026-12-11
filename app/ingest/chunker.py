"""Split a document into section chunks, each carrying team, date and version metadata."""

import re
from collections.abc import Iterator
from dataclasses import dataclass

from app.ingest.parser import Document

_HEADING = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    doc_id: str
    title: str
    team: str
    date: str
    version: str
    status: str
    chapter: str  # parent "##" heading when the chunk is a "###" subsection, else ""
    section: str  # most specific heading
    text: str

    @property
    def citation(self) -> str:
        parts = [f"{self.title} v{self.version}"]
        if self.chapter:
            parts.append(self.chapter)
        parts.append(self.section)
        return ", ".join(parts)

    @property
    def embedding_text(self) -> str:
        return f"{self.citation}\n{self.text}"


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def chunk_id_for(doc_id: str, section: str) -> str:
    """The base chunk ID for a section heading. Shared by indexing and section lookup."""
    return f"{doc_id}#{_slug(section)}"


def _iter_sections(body: str) -> Iterator[tuple[str, str, str]]:
    """Yield (chapter, section, text) for each "##" section, split further at "###" headings."""
    chapter = ""  # parent "##" heading, set only while inside a "###" subsection
    section = ""
    current_h2 = ""
    lines: list[str] = []
    in_fence = False

    def emit() -> Iterator[tuple[str, str, str]]:
        text = "\n".join(lines).strip()
        if section and text:
            yield chapter, section, text

    for line in body.splitlines():
        if line.startswith("```"):
            in_fence = not in_fence
        heading = None if in_fence else _HEADING.match(line)
        level = len(heading.group(1)) if heading else 0

        if level in (1, 2, 3):
            yield from emit()
            lines = []
            if level == 2:
                current_h2 = heading.group(2)
                chapter, section = "", current_h2
            elif level == 3:
                chapter, section = current_h2, heading.group(2)
            else:  # "#" document title: not a section of its own
                chapter, section = "", ""
        else:
            lines.append(line)

    yield from emit()


def chunk_document(document: Document) -> list[Chunk]:
    """Split a document into chunks. IDs are `<doc_id>#<section-slug>` and unique per document."""
    chunks: list[Chunk] = []
    seen: set[str] = set()
    for chapter, section, text in _iter_sections(document.body):
        base_id = chunk_id_for(document.doc_id, section)
        chunk_id = base_id
        suffix = 2
        while chunk_id in seen:
            chunk_id = f"{base_id}-{suffix}"
            suffix += 1
        seen.add(chunk_id)
        chunks.append(
            Chunk(
                chunk_id=chunk_id,
                doc_id=document.doc_id,
                title=document.title,
                team=document.team,
                date=document.date,
                version=document.version,
                status=document.status,
                chapter=chapter,
                section=section,
                text=text,
            )
        )
    return chunks
