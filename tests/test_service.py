"""Service-level access control tests against a real index.

Covers: key checks, team isolation, identical replies for missing and restricted content,
and audit log contents.
"""

import json

import pytest

from app.audit import AuditLog
from app.auth.keys import KeyStore, Unauthorized
from app.retrieval.access import NOT_FOUND_MESSAGE
from app.service import KnowledgeService

# Text that exists only in restricted documents. It must never appear in any response or log.
RESTRICTED_SNIPPETS = ["90,000 to 130,000", "Stages of Action", "strictly confidential"]
MISSING_QUERY = "What is the company's policy on pets in the office?"
RESTRICTED_QUERY = "What is the salary range for Band C?"


@pytest.fixture
def keys(tmp_path):
    return KeyStore(tmp_path / "api_keys.json")


@pytest.fixture
def audit(tmp_path):
    return AuditLog(tmp_path / "audit.log")


@pytest.fixture
def service(keys, audit, chroma_dir):
    return KnowledgeService(keys=keys, audit=audit, chroma_dir=chroma_dir)


@pytest.fixture
def hr_key(keys):
    return keys.create("hr", "test-hr")[1]


@pytest.fixture
def finance_key(keys):
    return keys.create("finance", "test-finance")[1]


@pytest.fixture
def general_key(keys):
    return keys.create("general", "test-general")[1]


def _log_entries(audit):
    return [json.loads(line) for line in audit.path.read_text(encoding="utf-8").splitlines()]


def test_hr_key_gets_current_leave_policy(service, hr_key):
    response = service.search(hr_key, "How many days of annual leave do employees get?")
    assert response.found
    assert response.results[0].citation == "Leave Policy v2.0, Annual Leave"
    assert "24 days" in response.results[0].text


def test_missing_key_is_unauthorized_and_logged(service, audit):
    with pytest.raises(Unauthorized):
        service.search(None, "annual leave")
    entry = _log_entries(audit)[-1]
    assert entry["outcome"] == "unauthorized"
    assert entry["key_id"] is None


def test_wrong_key_is_unauthorized(service, hr_key):
    with pytest.raises(Unauthorized):
        service.search(hr_key + "wrong", "annual leave")


def test_revoked_key_is_unauthorized(service, keys, hr_key):
    key_id = keys.find(hr_key).key_id
    keys.revoke(key_id)
    with pytest.raises(Unauthorized):
        service.search(hr_key, "annual leave")


def test_finance_cannot_see_salary_bands(service, finance_key):
    response = service.search(finance_key, RESTRICTED_QUERY)
    assert not response.found
    assert response.results == []


def test_finance_keyword_search_for_restricted_topic_is_generic_not_found(service, finance_key):
    response = service.search(finance_key, "salary bands")
    assert not response.found
    assert response.message == NOT_FOUND_MESSAGE
    assert response.results == []


def test_restricted_and_missing_get_identical_replies(service, finance_key, general_key):
    restricted = service.search(finance_key, RESTRICTED_QUERY)
    missing = service.search(finance_key, MISSING_QUERY)
    other_team = service.search(general_key, RESTRICTED_QUERY)

    assert restricted == missing == other_team
    assert restricted.message == NOT_FOUND_MESSAGE


def test_hr_key_can_see_salary_bands(service, hr_key):
    response = service.search(hr_key, RESTRICTED_QUERY)
    assert response.found
    assert response.results[0].doc_id == "hr-salary-bands"


def test_every_call_is_logged_with_team_and_outcome(service, audit, hr_key, finance_key):
    service.search(hr_key, "annual leave")
    service.search(finance_key, MISSING_QUERY)
    entries = _log_entries(audit)
    assert [(e["team"], e["outcome"]) for e in entries] == [("hr", "ok"), ("finance", "not_found")]


def test_audit_log_never_contains_keys_or_restricted_text(service, audit, hr_key, finance_key, general_key):
    service.search(hr_key, RESTRICTED_QUERY)
    service.search(finance_key, RESTRICTED_QUERY)
    service.search(general_key, MISSING_QUERY)
    with pytest.raises(Unauthorized):
        service.search("ska_wrong", "anything")

    log_text = audit.path.read_text(encoding="utf-8")
    for raw_key in (hr_key, finance_key, general_key, "ska_wrong"):
        assert raw_key not in log_text
    for snippet in RESTRICTED_SNIPPETS:
        assert snippet not in log_text
