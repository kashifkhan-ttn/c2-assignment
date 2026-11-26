"""Load Markdown documents with front matter and pick the current version of each."""

import re
from dataclasses import dataclass
from pathlib import Path

_FRONT_MATTER = re.compile(r"\A---[ \t]*\n(.*?)\n---[ \t]*\n(.*)\Z", re.DOTALL)
_REQUIRED_FIELDS = ("title", "doc_id", "team", "date", "version")


@dataclass(frozen=True)
class Document:
    doc_id: str
    title: str
    team: str
    date: str
    version: str
    status: str
    body: str
    path: Path


def parse_document(path: Path) -> Document:
    """Parse one Markdown file. Raises ValueError if front matter is missing or incomplete."""
    text = path.read_text(encoding="utf-8")
    match = _FRONT_MATTER.match(text)
    if not match:
        raise ValueError(f"{path.name}: missing front matter")

    meta: dict[str, str] = {}
    for line in match.group(1).splitlines():
        key, separator, value = line.partition(":")
        if separator:
            meta[key.strip()] = value.strip()

    missing = [field for field in _REQUIRED_FIELDS if not meta.get(field)]
    if missing:
        raise ValueError(f"{path.name}: missing front matter fields {missing}")

    return Document(
        doc_id=meta["doc_id"],
        title=meta["title"],
        team=meta["team"].lower(),
        date=meta["date"],
        version=meta["version"],
        status=meta.get("status", "current"),
        body=match.group(2),
        path=path,
    )


def load_documents(docs_dir: Path) -> list[Document]:
    """Parse every Markdown file in a directory."""
    return [parse_document(path) for path in sorted(docs_dir.glob("*.md"))]


def _version_key(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in re.findall(r"\d+", version))


def select_latest(documents: list[Document]) -> list[Document]:
    """Keep only the highest version of each doc_id, so superseded versions are never indexed."""
    latest: dict[str, Document] = {}
    for document in documents:
        current = latest.get(document.doc_id)
        if current is None or _version_key(document.version) > _version_key(current.version):
            latest[document.doc_id] = document
    return list(latest.values())
