import pytest

from app.ingest.indexer import build_index


@pytest.fixture(scope="session")
def chroma_dir(tmp_path_factory):
    """One real index shared by all tests that need search. Built once per test run."""
    path = tmp_path_factory.mktemp("chroma")
    count = build_index(chroma_dir=path)
    assert count > 200
    return path
