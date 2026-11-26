"""Team-filtered vector search followed by cross-encoder reranking."""

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import chromadb

from app import config
from app.retrieval.access import allowed_teams
from app.retrieval.models import embed_query, rerank


@dataclass(frozen=True)
class SearchResult:
    chunk_id: str
    doc_id: str
    title: str
    version: str
    chapter: str
    section: str
    citation: str
    text: str
    score: float


@lru_cache(maxsize=4)
def _collection(chroma_dir: str):
    client = chromadb.PersistentClient(path=chroma_dir)
    return client.get_collection(config.COLLECTION_NAME)


def search(
    query: str,
    team: str | None,
    top_k: int = 5,
    candidates: int = 20,
    chroma_dir: Path | None = None,
) -> list[SearchResult]:
    """Return the top_k most relevant chunks the caller's team is allowed to see.

    The team filter is applied inside the vector query, so restricted chunks never
    reach the reranker, the caller or an LLM.
    """
    if not query.strip():
        return []

    collection = _collection(str(chroma_dir or config.CHROMA_DIR))
    response = collection.query(
        query_embeddings=[embed_query(query)],
        n_results=candidates,
        where={"team": {"$in": allowed_teams(team)}},
    )

    ids = response["ids"][0]
    if not ids:
        return []
    documents = response["documents"][0]
    metadatas = response["metadatas"][0]

    scores = rerank(query, [f"{meta['citation']}\n{doc}" for meta, doc in zip(metadatas, documents)])
    ranked = sorted(zip(scores, ids, documents, metadatas), key=lambda item: item[0], reverse=True)

    return [
        SearchResult(
            chunk_id=chunk_id,
            doc_id=meta["doc_id"],
            title=meta["title"],
            version=meta["version"],
            chapter=meta["chapter"],
            section=meta["section"],
            citation=meta["citation"],
            text=document,
            score=score,
        )
        for score, chunk_id, document, meta in ranked[:top_k]
    ]
