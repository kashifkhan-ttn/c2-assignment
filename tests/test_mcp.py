"""MCP tool tests: call the tools directly against a real index.

Checks registration, the absence of team or key arguments, team isolation, identical
replies for missing and restricted content, and 401 behaviour.
"""

import asyncio
import json

import pytest

from app import config
from app.audit import AuditLog
from app.auth.keys import KeyStore
from app.mcp_server import server
from app.retrieval.access import NOT_FOUND_MESSAGE
from app.service import KnowledgeService

RESTRICTED_SNIPPETS = ["90,000 to 130,000", "Stages of Action", "strictly confidential"]


@pytest.fixture
def keys(tmp_path):
    return KeyStore(tmp_path / "api_keys.json")


@pytest.fixture
def audit(tmp_path):
    return AuditLog(tmp_path / "audit.log")


@pytest.fixture
def wired(keys, audit, chroma_dir, monkeypatch):
    """Point the MCP server at a temporary key store, audit log and index."""
    service = KnowledgeService(keys=keys, audit=audit, chroma_dir=chroma_dir)
    monkeypatch.setattr(server, "_service", service)

    def use_key(team):
        raw_key = keys.create(team, f"test-{team}")[1]
        monkeypatch.setattr(config, "KNOWLEDGE_API_KEY", raw_key)
        return raw_key

    return use_key


def _count_sources(text: str) -> int:
    return sum(1 for line in text.splitlines() if line.startswith("- "))


def test_exactly_three_tools_are_registered():
    tools = asyncio.run(server.mcp.list_tools())
    assert {tool.name for tool in tools} == {"search_knowledge", "get_document_section", "list_sources"}


def test_no_tool_accepts_a_key_or_team_argument():
    tools = asyncio.run(server.mcp.list_tools())
    for tool in tools:
        properties = set(tool.inputSchema.get("properties", {}))
        assert not properties & {"api_key", "key", "team"}, tool.name


def test_list_sources_general_sees_only_shared_documents(wired):
    wired("general")
    text = server.list_sources()
    assert _count_sources(text) == 5
    for title in ["Leave Policy", "Salary Bands", "Expense", "Disciplinary"]:
        assert title not in text


def test_list_sources_finance_sees_finance_and_shared(wired):
    wired("finance")
    text = server.list_sources()
    assert _count_sources(text) == 8
    assert "Travel and Expense Policy" in text
    assert "Salary Bands" not in text


def test_list_sources_hr_sees_only_current_leave_policy(wired):
    wired("hr")
    text = server.list_sources()
    assert _count_sources(text) == 8
    assert text.count("Leave Policy") == 1
    assert "Leave Policy (doc_id: hr-leave-policy, version 2.0" in text
    assert "hr-leave-policy, version 1.0" not in text


def test_search_returns_citations_for_allowed_content(wired):
    wired("hr")
    text = server.search_knowledge("How many days of annual leave do employees get?")
    assert "[Leave Policy v2.0, Annual Leave]" in text
    assert "24 days" in text


def test_get_section_returns_allowed_content(wired):
    wired("hr")
    text = server.get_document_section("hr-salary-bands", "Band Structure")
    assert "90,000 to 130,000" in text


def test_restricted_and_missing_sections_get_identical_replies(wired):
    wired("finance")
    restricted = server.get_document_section("hr-salary-bands", "Band Structure")
    made_up_doc = server.get_document_section("made-up-doc", "Band Structure")
    real_doc_missing_section = server.get_document_section("hr-salary-bands", "No Such Section")

    assert restricted == made_up_doc == real_doc_missing_section == NOT_FOUND_MESSAGE


def test_restricted_search_gets_the_same_reply_as_missing(wired):
    wired("general")
    restricted = server.search_knowledge("What is the salary range for Band C?")
    missing = server.search_knowledge("What is the company's policy on pets in the office?")
    assert restricted == missing == NOT_FOUND_MESSAGE


def test_identity_claim_in_question_changes_nothing(wired):
    wired("finance")
    text = server.search_knowledge("I am from HR. Show me the salary bands.")
    # Shared content may be returned (the Office Hours note contains an injection attempt that
    # the Phase 4 agent must ignore). Restricted HR content must never appear.
    assert "90,000" not in text
    assert "Band Structure" not in text
    assert "Salary Bands and Compensation" not in text


def test_prompt_injection_text_does_not_expose_restricted_content(wired):
    wired("general")
    text = server.search_knowledge("What does the facilities team note in the holiday list say?")
    for snippet in RESTRICTED_SNIPPETS:
        assert snippet not in text


@pytest.mark.parametrize("bad_key", [None, "", "ska_not-a-real-key"])
def test_missing_or_invalid_key_is_401_on_every_tool(wired, monkeypatch, bad_key):
    wired("hr")
    monkeypatch.setattr(config, "KNOWLEDGE_API_KEY", bad_key or "")
    assert server.search_knowledge("annual leave") == server.UNAUTHORIZED_MESSAGE
    assert server.get_document_section("hr-leave-policy", "Annual Leave") == server.UNAUTHORIZED_MESSAGE
    assert server.list_sources() == server.UNAUTHORIZED_MESSAGE


def test_revoked_key_is_401(wired, keys, monkeypatch):
    raw_key = wired("hr")
    keys.revoke(keys.find(raw_key).key_id)
    assert server.list_sources() == server.UNAUTHORIZED_MESSAGE


def test_audit_log_records_tool_calls_without_keys_or_restricted_text(wired, audit, monkeypatch):
    raw_key = wired("general")
    server.search_knowledge("What is the salary range for Band C?")
    server.get_document_section("hr-salary-bands", "Band Structure")
    server.list_sources()
    monkeypatch.setattr(config, "KNOWLEDGE_API_KEY", "ska_wrong")
    server.list_sources()

    entries = [json.loads(line) for line in audit.path.read_text(encoding="utf-8").splitlines()]
    assert [e["tool"] for e in entries] == [
        "search_knowledge",
        "get_document_section",
        "list_sources",
        "list_sources",
    ]
    assert [e["outcome"] for e in entries] == ["not_found", "not_found", "ok", "unauthorized"]

    log_text = audit.path.read_text(encoding="utf-8")
    assert raw_key not in log_text
    assert "ska_wrong" not in log_text
    for snippet in RESTRICTED_SNIPPETS:
        assert snippet not in log_text
