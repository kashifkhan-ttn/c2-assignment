"""The single entry point for callers (MCP tools and the API).

Every call authenticates, is filtered by the caller's team, applies the relevance cutoff,
and is written to the audit log. Missing and restricted content get the same response.
"""

from dataclasses import dataclass
from pathlib import Path

from app import config
from app.audit import AuditLog
from app.auth.keys import KeyStore, Unauthorized, authenticate
from app.retrieval.access import NOT_FOUND_MESSAGE
from app.retrieval.search import SearchResult
from app.retrieval.search import search as retrieve

SEARCH_TOOL = "search_knowledge"


@dataclass(frozen=True)
class SearchResponse:
    found: bool
    message: str
    results: list[SearchResult]


class KnowledgeService:
    def __init__(
        self,
        keys: KeyStore | None = None,
        audit: AuditLog | None = None,
        chroma_dir: Path | None = None,
    ) -> None:
        self.keys = keys or KeyStore()
        self.audit = audit or AuditLog()
        self.chroma_dir = chroma_dir

    def search(self, raw_key: str | None, query: str, top_k: int = 5) -> SearchResponse:
        """Raises Unauthorized for a missing, unknown or revoked key."""
        try:
            caller = authenticate(raw_key, self.keys)
        except Unauthorized:
            self.audit.record(tool=SEARCH_TOOL, outcome="unauthorized", query=query)
            raise

        hits = retrieve(query, caller.team, top_k=top_k, chroma_dir=self.chroma_dir)
        relevant = [hit for hit in hits if hit.score >= config.MIN_RELEVANCE_SCORE]

        if relevant:
            response = SearchResponse(found=True, message="", results=relevant)
            outcome = "ok"
        else:
            response = SearchResponse(found=False, message=NOT_FOUND_MESSAGE, results=[])
            outcome = "not_found"

        self.audit.record(
            tool=SEARCH_TOOL,
            outcome=outcome,
            team=caller.team,
            key_id=caller.key_id,
            query=query,
        )
        return response
