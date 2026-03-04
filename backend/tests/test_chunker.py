import pytest
from app.services.chunker import Chunker

@pytest.fixture(scope="module")
def chunker():
    return Chunker()

def test_split_short_text(chunker):
    """Short text should produce a single chunk."""
    chunks = chunker.split_text("Hello world, this is a test.")
    assert len(chunks) == 1
    assert chunks[0]["content"] == "Hello world, this is a test."
    assert chunks[0]["index"] == 0
    assert chunks[0]["token_count"] > 0

def test_split_long_text(chunker):
    """Long text should be split into multiple chunks."""
    long_text = "This is sentence number one. " * 200
    chunks = chunker.split_text(long_text, max_tokens=100)
    assert len(chunks) > 1
    for i, chunk in enumerate(chunks):
        assert chunk["index"] == i
        assert chunk["token_count"] <= 120  # some tolerance

def test_embed_produces_384_dims(chunker):
    embedding = chunker.embed("Hello world")
    assert embedding.shape == (384,)

def test_embed_batch(chunker):
    embeddings = chunker.embed_batch(["Hello", "World", "Test"])
    assert embeddings.shape == (3, 384)
