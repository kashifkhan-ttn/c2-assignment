"""Show what is in the vector index.

Usage: python -m scripts.index_stats
"""

from collections import Counter

import chromadb

from app import config


def main() -> None:
    client = chromadb.PersistentClient(path=str(config.CHROMA_DIR))
    collection = client.get_collection(config.COLLECTION_NAME)
    metadatas = collection.get(include=["metadatas"])["metadatas"]

    print(f"chunks: {collection.count()}")
    print(f"by team: {dict(Counter(meta['team'] for meta in metadatas))}")
    for team, title, version in sorted({(m["team"], m["title"], m["version"]) for m in metadatas}):
        print(f"  {team:8} {title} v{version}")


if __name__ == "__main__":
    main()
