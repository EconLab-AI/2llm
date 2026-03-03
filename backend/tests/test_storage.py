import pytest
import numpy as np
from app.services.storage import Storage

@pytest.fixture
def storage(tmp_path):
    db_path = str(tmp_path / "test.db")
    s = Storage(db_path)
    s.init_db()
    return s

def test_init_creates_tables(storage):
    tables = storage.list_tables()
    assert "documents" in tables
    assert "chunks" in tables

def test_insert_and_get_document(storage):
    doc_id = storage.insert_document(
        source_type="url",
        source="https://example.com",
        title="Example",
        full_markdown="# Hello\nWorld",
        metadata={"content_type": "text/html"},
    )
    doc = storage.get_document(doc_id)
    assert doc["title"] == "Example"
    assert doc["source_type"] == "url"
    assert doc["full_markdown"] == "# Hello\nWorld"

def test_insert_and_search_chunks(storage):
    doc_id = storage.insert_document(
        source_type="file", source="test.pdf",
        title="Test", full_markdown="# Test",
    )
    emb1 = np.random.rand(384).astype(np.float32)
    emb2 = np.random.rand(384).astype(np.float32)
    storage.insert_chunk(doc_id, "chunk one text", 0, 10, emb1)
    storage.insert_chunk(doc_id, "chunk two text", 1, 12, emb2)
    results = storage.search_chunks(emb1, top_k=1)
    assert len(results) == 1
    assert results[0]["content"] == "chunk one text"

def test_list_documents(storage):
    storage.insert_document(source_type="url", source="https://a.com", title="A", full_markdown="# A")
    storage.insert_document(source_type="file", source="b.pdf", title="B", full_markdown="# B")
    docs = storage.list_documents()
    assert len(docs) == 2

def test_delete_document_cascades_chunks(storage):
    doc_id = storage.insert_document(source_type="file", source="x.pdf", title="X", full_markdown="# X")
    emb = np.random.rand(384).astype(np.float32)
    storage.insert_chunk(doc_id, "text", 0, 5, emb)
    storage.delete_document(doc_id)
    assert storage.get_document(doc_id) is None
    assert storage.get_chunks_for_document(doc_id) == []
