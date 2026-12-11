"""The single entry point for callers (MCP tools and the API).

Every call authenticates, is filtered by the caller's team, and is written to the audit log.
Missing and restricted content get the same response.
"""

from dataclasses import dataclass
from pathlib import Path

from app import config
from app.audit import AuditLog
from app.auth.keys import Caller, KeyStore, Unauthorized, authenticate
from app.retrieval.access import NOT_FOUND_MESSAGE
from app.retrieval.lookup import Section, Source, get_section, list_sources
from app.retrieval.search import SearchResult
from app.retrieval.search import search as retrieve

SEARCH_TOOL = "search_knowledge"
SECTION_TOOL = "get_document_section"
SOURCES_TOOL = "list_sources"


@dataclass(frozen=True)
class SearchResponse:
    found: bool
    message: str
    results: list[SearchResult]


@dataclass(frozen=True)
class SectionResponse:
    found: bool
    message: str
    section: Section | None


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

    def _authenticate(self, raw_key: str | None, tool: str, query: str) -> Caller:
        """Raises Unauthorized for a missing, unknown or revoked key, after logging the attempt."""
        try:
            return authenticate(raw_key, self.keys)
        except Unauthorized:
            self.audit.record(tool=tool, outcome="unauthorized", query=query)
            raise

    def _log(self, caller: Caller, tool: str, outcome: str, query: str) -> None:
        self.audit.record(
            tool=tool,
            outcome=outcome,
            team=caller.team,
            key_id=caller.key_id,
            query=query,
        )

    def search(self, raw_key: str | None, query: str, top_k: int = 5) -> SearchResponse:
        caller = self._authenticate(raw_key, SEARCH_TOOL, query)

        hits = retrieve(query, caller.team, top_k=top_k, chroma_dir=self.chroma_dir)
        relevant = [hit for hit in hits if hit.score >= config.MIN_RELEVANCE_SCORE]

        if relevant:
            response = SearchResponse(found=True, message="", results=relevant)
            self._log(caller, SEARCH_TOOL, "ok", query)
        else:
            response = SearchResponse(found=False, message=NOT_FOUND_MESSAGE, results=[])
            self._log(caller, SEARCH_TOOL, "not_found", query)
        return response

    def get_section(self, raw_key: str | None, doc_id: str, section: str) -> SectionResponse:
        query = f"{doc_id} / {section}"
        caller = self._authenticate(raw_key, SECTION_TOOL, query)

        found_section = get_section(caller.team, doc_id, section, chroma_dir=self.chroma_dir)

        if found_section:
            response = SectionResponse(found=True, message="", section=found_section)
            self._log(caller, SECTION_TOOL, "ok", query)
        else:
            response = SectionResponse(found=False, message=NOT_FOUND_MESSAGE, section=None)
            self._log(caller, SECTION_TOOL, "not_found", query)
        return response

    def list_sources(self, raw_key: str | None) -> list[Source]:
        caller = self._authenticate(raw_key, SOURCES_TOOL, query="")
        sources = list_sources(caller.team, chroma_dir=self.chroma_dir)
        self._log(caller, SOURCES_TOOL, "ok", query="")
        return sources
