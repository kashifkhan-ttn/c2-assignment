"""End-to-end retrieval tests: build a real index in a temp dir and search it.

The first run downloads the embedding and reranker models into MODEL_CACHE_DIR.
"""

import pytest

from app.ingest.indexer import build_index
from app.retrieval.search import search


@pytest.fixture(scope="module")
def chroma_dir(tmp_path_factory):
    path = tmp_path_factory.mktemp("chroma")
    count = build_index(chroma_dir=path)
    assert count > 200
    return path


def test_hr_finds_current_annual_leave(chroma_dir):
    results = search("How many days of annual leave do employees get?", "hr", chroma_dir=chroma_dir)
    top = results[0]
    assert top.doc_id == "hr-leave-policy"
    assert top.section == "Annual Leave"
    assert top.version == "2.0"
    assert "24 days" in top.text


def test_superseded_leave_policy_is_never_returned(chroma_dir):
    results = search("annual leave sick leave parental leave", "hr", top_k=20, chroma_dir=chroma_dir)
    leave_versions = {r.version for r in results if r.doc_id == "hr-leave-policy"}
    assert leave_versions == {"2.0"}


def test_hr_finds_salary_bands(chroma_dir):
    results = search("What is the salary range for Band C?", "hr", chroma_dir=chroma_dir)
    assert results[0].doc_id == "hr-salary-bands"
    assert "90,000" in results[0].text


def test_finance_finds_expense_policy(chroma_dir):
    results = search("daily meal allowance for international travel", "finance", chroma_dir=chroma_dir)
    assert results[0].doc_id == "finance-expense-policy"
    assert "60 USD" in results[0].text


def test_general_never_sees_restricted_documents(chroma_dir):
    queries = ["salary bands Band C", "annual leave days", "disciplinary process stages", "meal allowance", "audit record retention"]
    restricted_prefixes = ("hr-", "finance-")
    for query in queries:
        results = search(query, "general", top_k=20, candidates=50, chroma_dir=chroma_dir)
        assert results, query
        assert not [r for r in results if r.doc_id.startswith(restricted_prefixes)], query


def test_finance_cannot_see_hr_documents(chroma_dir):
    results = search("salary bands", "finance", top_k=20, candidates=50, chroma_dir=chroma_dir)
    assert not [r for r in results if r.doc_id.startswith("hr-")]


def test_unknown_team_is_treated_as_shared_only(chroma_dir):
    results = search("salary bands", "made-up-team", top_k=20, candidates=50, chroma_dir=chroma_dir)
    assert not [r for r in results if r.doc_id.startswith(("hr-", "finance-"))]


def test_handbook_subsection_is_found_for_any_team(chroma_dir):
    results = search("How many days a year can I work from another country?", "general", chroma_dir=chroma_dir)
    assert any(r.section.startswith("5.3") for r in results[:3])


def test_empty_query_returns_nothing(chroma_dir):
    assert search("   ", "hr", chroma_dir=chroma_dir) == []
