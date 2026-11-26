import json

from app.audit import MAX_QUERY_CHARS, AuditLog


def test_record_writes_one_json_line(tmp_path):
    log = AuditLog(tmp_path / "audit.log")
    log.record(tool="search_knowledge", outcome="ok", team="hr", key_id="abcd1234", query="annual leave")

    lines = log.path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    entry = json.loads(lines[0])
    assert entry["tool"] == "search_knowledge"
    assert entry["outcome"] == "ok"
    assert entry["team"] == "hr"
    assert entry["key_id"] == "abcd1234"
    assert entry["query"] == "annual leave"
    assert entry["ts"]


def test_unauthorized_entry_has_no_team_or_key(tmp_path):
    log = AuditLog(tmp_path / "audit.log")
    log.record(tool="search_knowledge", outcome="unauthorized", query="x")
    entry = json.loads(log.path.read_text(encoding="utf-8"))
    assert entry["team"] is None
    assert entry["key_id"] is None


def test_long_query_is_truncated(tmp_path):
    log = AuditLog(tmp_path / "audit.log")
    log.record(tool="search_knowledge", outcome="ok", query="a" * (MAX_QUERY_CHARS + 50))
    entry = json.loads(log.path.read_text(encoding="utf-8"))
    assert len(entry["query"]) == MAX_QUERY_CHARS
