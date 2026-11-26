from pathlib import Path

from app import config
from app.ingest.chunker import chunk_document
from app.ingest.parser import Document, parse_document


def _document(body: str) -> Document:
    return Document("d", "Doc", "all", "2026-01-01", "1.0", "current", body, Path("d.md"))


def test_small_document_splits_by_h2():
    chunks = chunk_document(parse_document(config.DOCS_DIR / "hr_leave_policy_v2.md"))
    assert [c.section for c in chunks] == [
        "Annual Leave",
        "Sick Leave",
        "Parental Leave",
        "Requesting Leave",
    ]
    annual = chunks[0]
    assert annual.chunk_id == "hr-leave-policy#annual-leave"
    assert annual.team == "hr"
    assert annual.version == "2.0"
    assert annual.chapter == ""
    assert "24 days" in annual.text
    assert annual.citation == "Leave Policy v2.0, Annual Leave"


def test_handbook_splits_by_h3_and_keeps_chapter():
    chunks = chunk_document(parse_document(config.DOCS_DIR / "employee_handbook.md"))
    assert len(chunks) >= 190
    assert len({c.chunk_id for c in chunks}) == len(chunks)
    assert all(c.chapter and c.team == "all" for c in chunks)

    remote = [c for c in chunks if c.section.startswith("5.3")]
    assert len(remote) == 1
    assert remote[0].chapter == "5. Remote and Hybrid Working"
    assert "20 working days" in remote[0].text
    assert remote[0].citation.startswith("Employee Handbook 2026 v4.0, 5. Remote and Hybrid Working, 5.3")


def test_h2_text_before_first_h3_is_kept_as_chapter_chunk():
    chunks = chunk_document(_document("# T\n\n## Chapter\n\nIntro text.\n\n### 1.1 Sub\n\nSub text.\n"))
    assert [(c.chapter, c.section) for c in chunks] == [("", "Chapter"), ("Chapter", "1.1 Sub")]


def test_headings_inside_code_fences_are_not_split():
    chunks = chunk_document(_document("## A\n\n```\n## not a heading\n```\n\nmore\n"))
    assert len(chunks) == 1
    assert "## not a heading" in chunks[0].text


def test_duplicate_section_names_get_unique_ids():
    chunks = chunk_document(_document("## Same\n\none\n\n## Same\n\ntwo\n"))
    assert [c.chunk_id for c in chunks] == ["d#same", "d#same-2"]


def test_empty_sections_are_skipped():
    chunks = chunk_document(_document("## Empty\n\n## Full\n\ntext\n"))
    assert [c.section for c in chunks] == ["Full"]
