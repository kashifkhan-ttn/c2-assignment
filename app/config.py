"""Central configuration, read from environment variables (see .env.example)."""

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / ".env")


def _path(name: str, default: str) -> Path:
    """Read a path from the environment; relative paths resolve from the project root."""
    path = Path(os.getenv(name, default))
    return path if path.is_absolute() else PROJECT_ROOT / path


DOCS_DIR = _path("DOCS_DIR", "data/docs")
CHROMA_DIR = _path("CHROMA_DIR", "data/chroma")
MODEL_CACHE_DIR = _path("MODEL_CACHE_DIR", "data/models")
LLM_HOST = os.getenv("LLM_HOST", "http://localhost:11434")
LLM_MODEL = os.getenv("LLM_MODEL", "qwen2.5:7b")

# API key for the MCP server. Set it in the MCP client config or in .env (git-ignored), never in code.
KNOWLEDGE_API_KEY = os.getenv("KNOWLEDGE_API_KEY", "")
API_KEYS_FILE = _path("API_KEYS_FILE", "data/api_keys.json")
AUDIT_LOG_FILE = _path("AUDIT_LOG_FILE", "data/audit.log")

COLLECTION_NAME = "knowledge"
EMBED_MODEL = os.getenv("EMBED_MODEL", "BAAI/bge-small-en-v1.5")
RERANK_MODEL = os.getenv("RERANK_MODEL", "Xenova/ms-marco-MiniLM-L-6-v2")

# Reranker score below which a result counts as not relevant. Provisional; tuned in Phase 6.
MIN_RELEVANCE_SCORE = float(os.getenv("MIN_RELEVANCE_SCORE", "1.0"))
