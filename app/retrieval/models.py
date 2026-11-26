"""Local embedding and reranking models (ONNX via fastembed, no external API key)."""

from functools import lru_cache

from fastembed import TextEmbedding
from fastembed.rerank.cross_encoder import TextCrossEncoder

from app import config

# BGE models retrieve better when short queries carry this instruction.
_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


@lru_cache(maxsize=1)
def _embedder() -> TextEmbedding:
    return TextEmbedding(config.EMBED_MODEL, cache_dir=str(config.MODEL_CACHE_DIR))


@lru_cache(maxsize=1)
def _reranker() -> TextCrossEncoder:
    return TextCrossEncoder(config.RERANK_MODEL, cache_dir=str(config.MODEL_CACHE_DIR))


def embed_documents(texts: list[str]) -> list[list[float]]:
    return [vector.tolist() for vector in _embedder().embed(texts)]


def embed_query(query: str) -> list[float]:
    return next(iter(_embedder().embed([_QUERY_PREFIX + query]))).tolist()


def rerank(query: str, texts: list[str]) -> list[float]:
    """Return one relevance score per text, in the same order (higher is more relevant)."""
    return [float(score) for score in _reranker().rerank(query, texts)]
