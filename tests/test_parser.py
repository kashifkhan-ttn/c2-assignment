import pytest

from app import config
from app.ingest.parser import Document, load_documents, parse_document, select_latest


def _write(tmp_path, name: str, content: str):
    path = tmp_path / name
    path.write_text(content, encoding="utf-8")
    return path


def test_parse_document_reads_front_matter(tmp_path):
    path = _write(
        tmp_path,
        "doc.md",
        "---\ntitle: Test Doc\ndoc_id: test-doc\nteam: HR\ndate: 2026-01-01\nversion: 1.0\n---\n\n# Test Doc\n\n## A\n\nText.\n",
    )
    document = parse_document(path)
    assert document.doc_id == "test-doc"
    assert document.team == "hr"  # normalized to lower case
    assert document.status == "current"  # default when absent
    assert "## A" in document.body


def test_parse_document_rejects_missing_front_matter(tmp_path):
    path = _write(tmp_path, "doc.md", "# No front matter\n")
    with pytest.raises(ValueError, match="front matter"):
        parse_document(path)


def test_parse_document_rejects_missing_fields(tmp_path):
    path = _write(tmp_path, "doc.md", "---\ntitle: Only Title\n---\nbody\n")
    with pytest.raises(ValueError, match="missing front matter fields"):
        parse_document(path)


def test_select_latest_drops_superseded_leave_policy():
    documents = load_documents(config.DOCS_DIR)
    assert len(documents) == 12

    latest = select_latest(documents)
    assert len(latest) == 11

    leave = [d for d in latest if d.doc_id == "hr-leave-policy"]
    assert len(leave) == 1
    assert leave[0].version == "2.0"


def test_select_latest_compares_versions_numerically(tmp_path):
    def doc(version: str) -> Document:
        return Document("x", "X", "all", "2026-01-01", version, "current", "", tmp_path)

    assert select_latest([doc("1.9"), doc("1.10")])[0].version == "1.10"
