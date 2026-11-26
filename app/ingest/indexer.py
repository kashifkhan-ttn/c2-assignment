"""Build the vector index from the documents directory.

Run with: python -m app.ingest.indexer
"""

from pathlib import Path

import chromadb

from app import config
from app.ingest.chunker import Chunk, chunk_document
from app.ingest.parser import load_documents, select_latest
from app.retrieval.models import embed_documents

_BATCH_SIZE = 64


def _metadata(chunk: Chunk) -> dict[str, str]:
    return {
        "doc_id": chunk.doc_id,
        "title": chunk.title,
        "team": chunk.team,
        "date": chunk.date,
        "version": chunk.version,
        "status": chunk.status,
        "chapter": chunk.chapter,
        "section": chunk.section,
        "citation": chunk.citation,
    }


def build_index(docs_dir: Path | None = None, chroma_dir: Path | None = None) -> int:
    """(Re)build the index from scratch and return the number of chunks stored.

    Only the latest version of each document is indexed.
    """
    documents = select_latest(load_documents(docs_dir or config.DOCS_DIR))
    chunks = [chunk for document in documents for chunk in chunk_document(document)]

    client = chromadb.PersistentClient(path=str(chroma_dir or config.CHROMA_DIR))
    existing = {collection.name for collection in client.list_collections()}
    if config.COLLECTION_NAME in existing:
        client.delete_collection(config.COLLECTION_NAME)
    collection = client.create_collection(
        config.COLLECTION_NAME, metadata={"hnsw:space": "cosine"}
    )

    for start in range(0, len(chunks), _BATCH_SIZE):
        batch = chunks[start : start + _BATCH_SIZE]
        collection.add(
            ids=[chunk.chunk_id for chunk in batch],
            documents=[chunk.text for chunk in batch],
            embeddings=embed_documents([chunk.embedding_text for chunk in batch]),
            metadatas=[_metadata(chunk) for chunk in batch],
        )
    return len(chunks)


if __name__ == "__main__":
    count = build_index()
    print(f"Indexed {count} chunks into {config.CHROMA_DIR}")
