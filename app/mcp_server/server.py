"""MCP server exposing the knowledge base to Claude (stdio transport).

The caller's team comes from KNOWLEDGE_API_KEY, which the MCP client passes in its server
config. No tool takes a key or a team as an argument, so neither the model nor a question
can change who the caller is.

Run with: python -m app.mcp_server.server
"""

from mcp.server.fastmcp import FastMCP

from app import config
from app.auth.keys import Unauthorized
from app.service import KnowledgeService

mcp = FastMCP("secure-knowledge")

_service: KnowledgeService | None = None


def get_service() -> KnowledgeService:
    global _service
    if _service is None:
        _service = KnowledgeService()
    return _service


def _api_key() -> str | None:
    return config.KNOWLEDGE_API_KEY or None


UNAUTHORIZED_MESSAGE = "401 Unauthorized: a missing, invalid or revoked API key was supplied."


@mcp.tool()
def search_knowledge(query: str, top_k: int = 5) -> str:
    """Search the company documents the caller is allowed to read.

    Returns the most relevant sections with citations (document title, version, chapter and
    section). Use the citation when answering. If nothing relevant is found, the reply says so.

    Args:
        query: The question or keywords to search for.
        top_k: Maximum number of sections to return (1 to 10).
    """
    try:
        response = get_service().search(_api_key(), query, top_k=max(1, min(top_k, 10)))
    except Unauthorized:
        return UNAUTHORIZED_MESSAGE
    if not response.found:
        return response.message
    blocks = [f"[{hit.citation}]\n{hit.text}" for hit in response.results]
    return "\n\n---\n\n".join(blocks)


@mcp.tool()
def get_document_section(doc_id: str, section: str) -> str:
    """Return the full text of one section of a document the caller is allowed to read.

    Args:
        doc_id: Document identifier as shown by list_sources, for example "hr-leave-policy".
        section: The exact section heading, for example "Annual Leave" or
            "5.3 Working From Another Country" for the handbook.
    """
    try:
        response = get_service().get_section(_api_key(), doc_id, section)
    except Unauthorized:
        return UNAUTHORIZED_MESSAGE
    if not response.found or response.section is None:
        return response.message
    return f"[{response.section.citation}]\n{response.section.text}"


@mcp.tool()
def list_sources() -> str:
    """List the documents the caller is allowed to read, with title, version and date."""
    try:
        sources = get_service().list_sources(_api_key())
    except Unauthorized:
        return UNAUTHORIZED_MESSAGE
    if not sources:
        return "No documents are available."
    lines = [
        f"- {source.title} (doc_id: {source.doc_id}, version {source.version}, dated {source.date})"
        for source in sources
    ]
    return "\n".join(lines)


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
