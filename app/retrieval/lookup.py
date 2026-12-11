"""Exact section lookup and source listing, both filtered by the caller's team."""

from dataclasses import dataclass
from pathlib import Path

import chromadb

from app import config
from app.ingest.chunker import chunk_id_for
from app.retrieval.access import allowed_teams


@dataclass(frozen=True)
class Section:
    doc_id: str
    title: str
    version: str
    chapter: str
    section: str
    citation: str
    text: str


@dataclass(frozen=True)
class Source:
    doc_id: str
    title: str
    version: str
    date: str
    team: str


def _collection(chroma_dir: Path | None):
    client = chromadb.PersistentClient(path=str(chroma_dir or config.CHROMA_DIR))
    return client.get_collection(config.COLLECTION_NAME)


def get_section(
    team: str | None, doc_id: str, section: str, chroma_dir: Path | None = None
) -> Section | None:
    """Return one section if it exists AND the caller's team may see it, otherwise None.

    Missing and restricted sections take the same path and return the same None, so a
    caller cannot tell them apart.
    """
    if not doc_id.strip() or not section.strip():
        return None
    response = _collection(chroma_dir).get(
        ids=[chunk_id_for(doc_id.strip(), section.strip())],
        where={"team": {"$in": allowed_teams(team)}},
        include=["documents", "metadatas"],
    )
    if not response["ids"]:
        return None
    meta = response["metadatas"][0]
    return Section(
        doc_id=meta["doc_id"],
        title=meta["title"],
        version=meta["version"],
        chapter=meta["chapter"],
        section=meta["section"],
        citation=meta["citation"],
        text=response["documents"][0],
    )


def list_sources(team: str | None, chroma_dir: Path | None = None) -> list[Source]:
    """One entry per document the caller's team may see. Only current versions are indexed."""
    metadatas = _collection(chroma_dir).get(
        where={"team": {"$in": allowed_teams(team)}},
        include=["metadatas"],
    )["metadatas"]

    sources: dict[str, Source] = {}
    for meta in metadatas:
        if meta["doc_id"] not in sources:
            sources[meta["doc_id"]] = Source(
                doc_id=meta["doc_id"],
                title=meta["title"],
                version=meta["version"],
                date=meta["date"],
                team=meta["team"],
            )
    return sorted(sources.values(), key=lambda source: (source.team, source.title))
