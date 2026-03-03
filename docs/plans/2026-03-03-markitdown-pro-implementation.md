# MarkItDown Pro Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a local tool combining MarkItDown + Crawl4AI with a Liquid Glass React UI and MCP server for token-efficient Claude Code integration.

**Architecture:** Monolith FastAPI backend with embedded SQLite+sqlite-vec for chunk storage. Separate MCP server process sharing the same DB. React+Vite frontend with Apple Liquid Glass design.

**Tech Stack:** Python 3.12, FastAPI, markitdown, crawl4ai, sqlite-vec, sentence-transformers, FastMCP | React 19, Vite, Tailwind CSS v4, Framer Motion

**Design Doc:** `docs/plans/2026-03-03-markitdown-pro-design.md`

---

## Task 1: Backend Project Scaffolding

**Files:**
- Create: `backend/pyproject.toml`
- Create: `backend/app/__init__.py`
- Create: `backend/app/main.py`

**Step 1: Create pyproject.toml with all dependencies**

```toml
[project]
name = "markitdown-pro"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "fastapi>=0.115.0",
    "uvicorn[standard]>=0.34.0",
    "markitdown[all]>=0.1.0",
    "crawl4ai>=0.8.0",
    "sentence-transformers>=3.0.0",
    "sqlite-vec>=0.1.0",
    "python-multipart>=0.0.9",
    "mcp[cli]>=1.0.0",
]

[project.optional-dependencies]
dev = ["pytest>=8.0", "pytest-asyncio>=0.24", "httpx>=0.27"]
```

**Step 2: Create minimal FastAPI app**

```python
# backend/app/__init__.py
# (empty)

# backend/app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="MarkItDown Pro", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/health")
async def health():
    return {"status": "ok"}
```

**Step 3: Create venv and install dependencies**

Run:
```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

**Step 4: Verify server starts**

Run: `cd backend && .venv/bin/uvicorn app.main:app --port 8000`
Expected: Server starts, `curl http://localhost:8000/api/health` returns `{"status":"ok"}`

**Step 5: Commit**

```bash
git add backend/
git commit -m "feat: scaffold backend with FastAPI and dependencies"
```

---

## Task 2: Storage Layer (SQLite + sqlite-vec)

**Files:**
- Create: `backend/app/services/storage.py`
- Create: `backend/tests/test_storage.py`

**Step 1: Write failing tests for storage**

```python
# backend/tests/test_storage.py
import pytest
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
    # 384-dim fake embeddings
    import numpy as np
    emb1 = np.random.rand(384).astype(np.float32)
    emb2 = np.random.rand(384).astype(np.float32)
    storage.insert_chunk(doc_id, "chunk one text", 0, 10, emb1)
    storage.insert_chunk(doc_id, "chunk two text", 1, 12, emb2)

    results = storage.search_chunks(emb1, top_k=1)
    assert len(results) == 1
    assert results[0]["content"] == "chunk one text"

def test_list_documents(storage):
    storage.insert_document(
        source_type="url", source="https://a.com",
        title="A", full_markdown="# A",
    )
    storage.insert_document(
        source_type="file", source="b.pdf",
        title="B", full_markdown="# B",
    )
    docs = storage.list_documents()
    assert len(docs) == 2

def test_delete_document_cascades_chunks(storage):
    import numpy as np
    doc_id = storage.insert_document(
        source_type="file", source="x.pdf",
        title="X", full_markdown="# X",
    )
    emb = np.random.rand(384).astype(np.float32)
    storage.insert_chunk(doc_id, "text", 0, 5, emb)
    storage.delete_document(doc_id)
    assert storage.get_document(doc_id) is None
    assert storage.get_chunks_for_document(doc_id) == []
```

**Step 2: Run tests to verify they fail**

Run: `cd backend && .venv/bin/pytest tests/test_storage.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'app.services.storage'`

**Step 3: Implement storage layer**

```python
# backend/app/services/__init__.py
# (empty)

# backend/app/services/storage.py
import json
import sqlite3
import uuid
from pathlib import Path
from typing import Any

import numpy as np
import sqlite_vec


class Storage:
    def __init__(self, db_path: str = "data.db"):
        self.db_path = db_path

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.enable_load_extension(True)
        sqlite_vec.load(conn)
        conn.enable_load_extension(False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def init_db(self) -> None:
        conn = self._connect()
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS documents (
                id          TEXT PRIMARY KEY,
                source_type TEXT NOT NULL,
                source      TEXT NOT NULL,
                title       TEXT,
                full_markdown TEXT NOT NULL,
                metadata    TEXT,
                created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS chunks (
                id          TEXT PRIMARY KEY,
                document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
                content     TEXT NOT NULL,
                chunk_index INTEGER NOT NULL,
                token_count INTEGER
            );
        """)
        conn.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS chunk_embeddings USING vec0(
                chunk_id TEXT PRIMARY KEY,
                embedding float[384]
            )
        """)
        conn.commit()
        conn.close()

    def list_tables(self) -> list[str]:
        conn = self._connect()
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
        conn.close()
        return [r["name"] for r in rows]

    def insert_document(self, source_type: str, source: str,
                        title: str, full_markdown: str,
                        metadata: dict | None = None) -> str:
        doc_id = str(uuid.uuid4())
        conn = self._connect()
        conn.execute(
            "INSERT INTO documents (id, source_type, source, title, full_markdown, metadata) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (doc_id, source_type, source, title, full_markdown,
             json.dumps(metadata) if metadata else None),
        )
        conn.commit()
        conn.close()
        return doc_id

    def get_document(self, doc_id: str) -> dict | None:
        conn = self._connect()
        row = conn.execute(
            "SELECT * FROM documents WHERE id = ?", (doc_id,)
        ).fetchone()
        conn.close()
        if row is None:
            return None
        d = dict(row)
        if d.get("metadata"):
            d["metadata"] = json.loads(d["metadata"])
        return d

    def list_documents(self) -> list[dict]:
        conn = self._connect()
        rows = conn.execute(
            "SELECT id, source_type, source, title, created_at FROM documents "
            "ORDER BY created_at DESC"
        ).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    def delete_document(self, doc_id: str) -> None:
        conn = self._connect()
        # Delete embeddings for all chunks of this doc
        chunk_ids = [r["id"] for r in conn.execute(
            "SELECT id FROM chunks WHERE document_id = ?", (doc_id,)
        ).fetchall()]
        for cid in chunk_ids:
            conn.execute(
                "DELETE FROM chunk_embeddings WHERE chunk_id = ?", (cid,)
            )
        conn.execute("DELETE FROM chunks WHERE document_id = ?", (doc_id,))
        conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
        conn.commit()
        conn.close()

    def insert_chunk(self, document_id: str, content: str,
                     chunk_index: int, token_count: int,
                     embedding: np.ndarray) -> str:
        chunk_id = str(uuid.uuid4())
        conn = self._connect()
        conn.execute(
            "INSERT INTO chunks (id, document_id, content, chunk_index, token_count) "
            "VALUES (?, ?, ?, ?, ?)",
            (chunk_id, document_id, content, chunk_index, token_count),
        )
        conn.execute(
            "INSERT INTO chunk_embeddings (chunk_id, embedding) VALUES (?, ?)",
            (chunk_id, sqlite_vec.serialize_float32(embedding)),
        )
        conn.commit()
        conn.close()
        return chunk_id

    def get_chunks_for_document(self, doc_id: str) -> list[dict]:
        conn = self._connect()
        rows = conn.execute(
            "SELECT * FROM chunks WHERE document_id = ? ORDER BY chunk_index",
            (doc_id,),
        ).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    def search_chunks(self, query_embedding: np.ndarray,
                      top_k: int = 3) -> list[dict]:
        conn = self._connect()
        query_blob = sqlite_vec.serialize_float32(query_embedding)
        rows = conn.execute("""
            SELECT c.id, c.document_id, c.content, c.chunk_index,
                   c.token_count, ce.distance
            FROM chunk_embeddings ce
            JOIN chunks c ON c.id = ce.chunk_id
            WHERE ce.embedding MATCH ? AND k = ?
            ORDER BY ce.distance
        """, (query_blob, top_k)).fetchall()
        conn.close()
        return [dict(r) for r in rows]
```

**Step 4: Run tests to verify they pass**

Run: `cd backend && .venv/bin/pytest tests/test_storage.py -v`
Expected: All 5 tests PASS

**Step 5: Commit**

```bash
git add backend/app/services/ backend/tests/
git commit -m "feat: add storage layer with SQLite + sqlite-vec"
```

---

## Task 3: Chunker Service (Text Splitting + Embeddings)

**Files:**
- Create: `backend/app/services/chunker.py`
- Create: `backend/tests/test_chunker.py`

**Step 1: Write failing tests**

```python
# backend/tests/test_chunker.py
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
```

**Step 2: Run tests to verify they fail**

Run: `cd backend && .venv/bin/pytest tests/test_chunker.py -v`
Expected: FAIL — `ModuleNotFoundError`

**Step 3: Implement chunker**

```python
# backend/app/services/chunker.py
import re
from typing import Any

import numpy as np
from sentence_transformers import SentenceTransformer


class Chunker:
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self._model = SentenceTransformer(model_name)
        self._tokenizer = self._model.tokenizer

    def _count_tokens(self, text: str) -> int:
        return len(self._tokenizer.encode(text, add_special_tokens=False))

    def split_text(self, text: str, max_tokens: int = 500) -> list[dict[str, Any]]:
        paragraphs = re.split(r"\n{2,}", text.strip())
        chunks: list[dict[str, Any]] = []
        current = ""
        current_tokens = 0

        for para in paragraphs:
            para_tokens = self._count_tokens(para)
            if current and current_tokens + para_tokens > max_tokens:
                chunks.append({
                    "content": current.strip(),
                    "index": len(chunks),
                    "token_count": current_tokens,
                })
                current = para
                current_tokens = para_tokens
            else:
                current = f"{current}\n\n{para}" if current else para
                current_tokens += para_tokens

        if current.strip():
            chunks.append({
                "content": current.strip(),
                "index": len(chunks),
                "token_count": self._count_tokens(current.strip()),
            })

        return chunks

    def embed(self, text: str) -> np.ndarray:
        return self._model.encode(text, normalize_embeddings=True)

    def embed_batch(self, texts: list[str]) -> np.ndarray:
        return self._model.encode(texts, normalize_embeddings=True, batch_size=32)
```

**Step 4: Run tests**

Run: `cd backend && .venv/bin/pytest tests/test_chunker.py -v`
Expected: All 4 tests PASS (first run downloads ~80MB model)

**Step 5: Commit**

```bash
git add backend/app/services/chunker.py backend/tests/test_chunker.py
git commit -m "feat: add chunker service with text splitting and embeddings"
```

---

## Task 4: Converter Service (MarkItDown + Crawl4AI Wrapper)

**Files:**
- Create: `backend/app/services/converter.py`
- Create: `backend/tests/test_converter.py`

**Step 1: Write failing tests**

```python
# backend/tests/test_converter.py
import pytest
from app.services.converter import Converter

@pytest.fixture
def converter():
    return Converter()

def test_convert_local_file(converter, tmp_path):
    """Convert a plain text file to markdown."""
    f = tmp_path / "test.txt"
    f.write_text("Hello World\nThis is a test file.")
    result = converter.convert_file(str(f))
    assert result["markdown"]
    assert result["title"]
    assert result["source_type"] == "file"

@pytest.mark.asyncio
async def test_convert_url(converter):
    """Convert a simple URL to markdown."""
    result = await converter.convert_url("https://example.com")
    assert result["markdown"]
    assert "Example Domain" in result["markdown"]
    assert result["source_type"] == "url"
```

**Step 2: Run tests to verify they fail**

Run: `cd backend && .venv/bin/pytest tests/test_converter.py -v`
Expected: FAIL

**Step 3: Implement converter**

```python
# backend/app/services/converter.py
import asyncio
from pathlib import Path

from markitdown import MarkItDown
from crawl4ai import AsyncWebCrawler


class Converter:
    def __init__(self):
        self._md = MarkItDown()

    def convert_file(self, file_path: str) -> dict:
        result = self._md.convert(file_path)
        title = Path(file_path).stem
        # Try to extract title from first markdown heading
        for line in (result.text_content or "").split("\n"):
            if line.startswith("# "):
                title = line[2:].strip()
                break
        return {
            "markdown": result.text_content or "",
            "title": title,
            "source": Path(file_path).name,
            "source_type": "file",
        }

    async def convert_url(self, url: str) -> dict:
        async with AsyncWebCrawler() as crawler:
            result = await crawler.arun(url=url)
        title = url
        markdown = result.markdown or ""
        for line in markdown.split("\n"):
            if line.startswith("# "):
                title = line[2:].strip()
                break
        return {
            "markdown": markdown,
            "title": title,
            "source": url,
            "source_type": "url",
        }
```

**Step 4: Run tests**

Run: `cd backend && .venv/bin/pytest tests/test_converter.py -v`
Expected: All 2 tests PASS

**Step 5: Commit**

```bash
git add backend/app/services/converter.py backend/tests/test_converter.py
git commit -m "feat: add converter service wrapping MarkItDown and Crawl4AI"
```

---

## Task 5: Pydantic Models

**Files:**
- Create: `backend/app/models.py`

**Step 1: Create models**

```python
# backend/app/models.py
from pydantic import BaseModel, HttpUrl


class ConvertUrlRequest(BaseModel):
    url: str

class SearchRequest(BaseModel):
    query: str
    top_k: int = 3

class DocumentSummary(BaseModel):
    id: str
    source_type: str
    source: str
    title: str | None
    chunk_count: int
    created_at: str

class ChunkResult(BaseModel):
    id: str
    document_id: str
    content: str
    chunk_index: int
    token_count: int | None
    distance: float | None = None

class ConvertResponse(BaseModel):
    document_id: str
    title: str
    chunk_count: int
    message: str
```

**Step 2: Commit**

```bash
git add backend/app/models.py
git commit -m "feat: add Pydantic request/response models"
```

---

## Task 6: REST API Endpoints

**Files:**
- Create: `backend/app/api/__init__.py`
- Create: `backend/app/api/convert.py`
- Create: `backend/app/api/search.py`
- Create: `backend/app/api/documents.py`
- Modify: `backend/app/main.py` (register routers)
- Create: `backend/tests/test_api.py`

**Step 1: Write failing API tests**

```python
# backend/tests/test_api.py
import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app

@pytest.fixture
def anyio_backend():
    return "asyncio"

@pytest.mark.anyio
async def test_health():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.get("/api/health")
        assert r.status_code == 200

@pytest.mark.anyio
async def test_convert_url():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.post("/api/convert/url", json={"url": "https://example.com"})
        assert r.status_code == 200
        data = r.json()
        assert "document_id" in data
        assert data["chunk_count"] > 0

@pytest.mark.anyio
async def test_list_documents():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.get("/api/documents")
        assert r.status_code == 200
        assert isinstance(r.json(), list)

@pytest.mark.anyio
async def test_search():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # First convert something
        await client.post("/api/convert/url", json={"url": "https://example.com"})
        # Then search
        r = await client.post("/api/search", json={"query": "example domain", "top_k": 2})
        assert r.status_code == 200
        assert isinstance(r.json(), list)
```

**Step 2: Run tests to verify they fail**

Run: `cd backend && .venv/bin/pytest tests/test_api.py -v`
Expected: FAIL

**Step 3: Implement API routers**

```python
# backend/app/api/__init__.py
# (empty)

# backend/app/api/convert.py
from fastapi import APIRouter, UploadFile, File, BackgroundTasks
from app.models import ConvertUrlRequest, ConvertResponse
from app.services.converter import Converter
from app.services.chunker import Chunker
from app.services.storage import Storage
import tempfile, shutil

router = APIRouter(prefix="/api/convert", tags=["convert"])
converter = Converter()
chunker = Chunker()
storage = Storage()

@router.post("/url", response_model=ConvertResponse)
async def convert_url(req: ConvertUrlRequest):
    result = await converter.convert_url(req.url)
    doc_id = storage.insert_document(
        source_type=result["source_type"],
        source=result["source"],
        title=result["title"],
        full_markdown=result["markdown"],
    )
    chunks = chunker.split_text(result["markdown"])
    texts = [c["content"] for c in chunks]
    embeddings = chunker.embed_batch(texts)
    for chunk, emb in zip(chunks, embeddings):
        storage.insert_chunk(doc_id, chunk["content"], chunk["index"], chunk["token_count"], emb)
    return ConvertResponse(
        document_id=doc_id, title=result["title"],
        chunk_count=len(chunks), message="Converted and stored",
    )

@router.post("/file", response_model=ConvertResponse)
async def convert_file(file: UploadFile = File(...)):
    with tempfile.NamedTemporaryFile(delete=False, suffix=f"_{file.filename}") as tmp:
        shutil.copyfileobj(file.file, tmp)
        tmp_path = tmp.name
    result = converter.convert_file(tmp_path)
    doc_id = storage.insert_document(
        source_type=result["source_type"],
        source=file.filename or "unknown",
        title=result["title"],
        full_markdown=result["markdown"],
    )
    chunks = chunker.split_text(result["markdown"])
    texts = [c["content"] for c in chunks]
    embeddings = chunker.embed_batch(texts)
    for chunk, emb in zip(chunks, embeddings):
        storage.insert_chunk(doc_id, chunk["content"], chunk["index"], chunk["token_count"], emb)
    import os; os.unlink(tmp_path)
    return ConvertResponse(
        document_id=doc_id, title=result["title"],
        chunk_count=len(chunks), message="Converted and stored",
    )

# backend/app/api/search.py
from fastapi import APIRouter
from app.models import SearchRequest, ChunkResult
from app.services.chunker import Chunker
from app.services.storage import Storage

router = APIRouter(prefix="/api", tags=["search"])
chunker = Chunker()
storage = Storage()

@router.post("/search", response_model=list[ChunkResult])
async def search(req: SearchRequest):
    query_emb = chunker.embed(req.query)
    results = storage.search_chunks(query_emb, top_k=req.top_k)
    return [ChunkResult(**r) for r in results]

# backend/app/api/documents.py
from fastapi import APIRouter, HTTPException
from app.services.storage import Storage

router = APIRouter(prefix="/api/documents", tags=["documents"])
storage = Storage()

@router.get("")
async def list_documents():
    docs = storage.list_documents()
    return docs

@router.get("/{doc_id}")
async def get_document(doc_id: str):
    doc = storage.get_document(doc_id)
    if not doc:
        raise HTTPException(404, "Document not found")
    return doc

@router.get("/{doc_id}/chunks")
async def get_chunks(doc_id: str):
    return storage.get_chunks_for_document(doc_id)

@router.delete("/{doc_id}")
async def delete_document(doc_id: str):
    storage.delete_document(doc_id)
    return {"message": "Deleted"}
```

**Step 4: Update main.py to register routers and init DB on startup**

```python
# backend/app/main.py
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import convert, search, documents
from app.services.storage import Storage

@asynccontextmanager
async def lifespan(app: FastAPI):
    Storage().init_db()
    yield

app = FastAPI(title="MarkItDown Pro", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(convert.router)
app.include_router(search.router)
app.include_router(documents.router)

@app.get("/api/health")
async def health():
    return {"status": "ok"}
```

**Step 5: Run tests**

Run: `cd backend && .venv/bin/pytest tests/test_api.py -v`
Expected: All 4 tests PASS

**Step 6: Commit**

```bash
git add backend/app/ backend/tests/
git commit -m "feat: add REST API endpoints for convert, search, documents"
```

---

## Task 7: MCP Server

**Files:**
- Create: `backend/mcp_server.py`

**Step 1: Implement MCP server using FastMCP**

```python
# backend/mcp_server.py
"""MCP Server for MarkItDown Pro - runs as separate stdio process."""
import asyncio
import os
from mcp.server.fastmcp import FastMCP
from app.services.converter import Converter
from app.services.chunker import Chunker
from app.services.storage import Storage

DB_PATH = os.environ.get("MARKITDOWN_DB", "data.db")

mcp = FastMCP("markitdown-pro")
converter = Converter()
chunker = Chunker()
storage = Storage(DB_PATH)
storage.init_db()


@mcp.tool()
async def convert_and_store(source: str) -> str:
    """Convert a URL or local file path to markdown, chunk it, and store.

    Args:
        source: A URL (https://...) or local file path to convert.
    """
    if source.startswith(("http://", "https://")):
        result = await converter.convert_url(source)
    else:
        result = converter.convert_file(source)

    doc_id = storage.insert_document(
        source_type=result["source_type"],
        source=result["source"],
        title=result["title"],
        full_markdown=result["markdown"],
    )
    chunks = chunker.split_text(result["markdown"])
    texts = [c["content"] for c in chunks]
    embeddings = chunker.embed_batch(texts)
    for chunk, emb in zip(chunks, embeddings):
        storage.insert_chunk(doc_id, chunk["content"], chunk["index"],
                             chunk["token_count"], emb)

    return f"Stored '{result['title']}' ({len(chunks)} chunks, id={doc_id})"


@mcp.tool()
def search_chunks(query: str, top_k: int = 3) -> str:
    """Semantic search over all stored document chunks.

    Args:
        query: Natural language search query.
        top_k: Number of top results to return (default 3).
    """
    query_emb = chunker.embed(query)
    results = storage.search_chunks(query_emb, top_k=top_k)
    if not results:
        return "No matching chunks found."
    parts = []
    for r in results:
        parts.append(f"[score={1-r['distance']:.2f}] {r['content'][:500]}")
    return "\n---\n".join(parts)


@mcp.tool()
def list_documents() -> str:
    """List all stored documents with title, source, and type."""
    docs = storage.list_documents()
    if not docs:
        return "No documents stored yet."
    lines = [f"- {d['title']} ({d['source_type']}: {d['source']})" for d in docs]
    return "\n".join(lines)


if __name__ == "__main__":
    mcp.run(transport="stdio")
```

**Step 2: Test MCP server starts**

Run: `cd backend && echo '{}' | .venv/bin/python mcp_server.py`
Expected: Server initializes without error (will wait for MCP protocol messages)

**Step 3: Commit**

```bash
git add backend/mcp_server.py
git commit -m "feat: add MCP server with convert, search, list tools"
```

---

## Task 8: Frontend Scaffolding (React + Vite + Tailwind)

**Files:**
- Create: `frontend/` (via Vite scaffolding)
- Modify: `frontend/tailwind.config.ts`
- Create: `frontend/src/styles/glass.css`

**Step 1: Scaffold React + Vite + TypeScript project**

Run:
```bash
cd /Users/giulianofalco/Desktop/markitdown
npm create vite@latest frontend -- --template react-ts
cd frontend
npm install
npm install -D tailwindcss @tailwindcss/vite
npm install framer-motion react-dropzone react-markdown rehype-highlight
```

**Step 2: Configure Tailwind v4**

```css
/* frontend/src/index.css - replace contents */
@import "tailwindcss";
@import "./styles/glass.css";
```

```typescript
// frontend/vite.config.ts
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    proxy: {
      '/api': 'http://localhost:8000',
    },
  },
})
```

**Step 3: Create Liquid Glass CSS**

```css
/* frontend/src/styles/glass.css */
@keyframes mesh-shift {
  0%, 100% { background-position: 0% 50%; }
  50% { background-position: 100% 50%; }
}

.mesh-bg {
  background: linear-gradient(135deg, #667eea33, #764ba233, #f093fb22, #a18cd133);
  background-size: 400% 400%;
  animation: mesh-shift 20s ease infinite;
  min-height: 100vh;
}

.glass-panel {
  backdrop-filter: blur(40px);
  -webkit-backdrop-filter: blur(40px);
  background: rgba(255, 255, 255, 0.18);
  border: 1px solid rgba(255, 255, 255, 0.3);
  border-radius: 24px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.08);
}

.glass-deep {
  backdrop-filter: blur(60px);
  -webkit-backdrop-filter: blur(60px);
  background: rgba(255, 255, 255, 0.1);
  border: 1px solid rgba(255, 255, 255, 0.15);
  border-radius: 16px;
}

.glass-card {
  backdrop-filter: blur(20px);
  -webkit-backdrop-filter: blur(20px);
  background: rgba(255, 255, 255, 0.12);
  border: 1px solid rgba(255, 255, 255, 0.2);
  border-radius: 16px;
  transition: all 0.3s cubic-bezier(0.25, 0.46, 0.45, 0.94);
}

.glass-card:hover {
  transform: perspective(1000px) rotateX(1deg) rotateY(-1deg) translateY(-2px);
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.12);
  background: rgba(255, 255, 255, 0.2);
}

.glass-input {
  backdrop-filter: blur(10px);
  background: rgba(255, 255, 255, 0.35);
  border: 1px solid rgba(255, 255, 255, 0.4);
  border-radius: 12px;
  outline: none;
  transition: all 0.2s ease;
}

.glass-input:focus {
  background: rgba(255, 255, 255, 0.5);
  border-color: rgba(102, 126, 234, 0.5);
  box-shadow: 0 0 20px rgba(102, 126, 234, 0.15);
}

/* Dark mode */
@media (prefers-color-scheme: dark) {
  .mesh-bg {
    background: linear-gradient(135deg, #1a1a2e, #16213e, #0f3460, #1a1a2e);
    background-size: 400% 400%;
    animation: mesh-shift 20s ease infinite;
  }
  .glass-panel {
    background: rgba(0, 0, 0, 0.3);
    border-color: rgba(255, 255, 255, 0.08);
  }
  .glass-deep {
    background: rgba(0, 0, 0, 0.2);
    border-color: rgba(255, 255, 255, 0.05);
  }
  .glass-card {
    background: rgba(255, 255, 255, 0.05);
    border-color: rgba(255, 255, 255, 0.08);
  }
  .glass-card:hover {
    background: rgba(255, 255, 255, 0.1);
  }
  .glass-input {
    background: rgba(255, 255, 255, 0.08);
    border-color: rgba(255, 255, 255, 0.1);
    color: white;
  }
  .glass-input:focus {
    background: rgba(255, 255, 255, 0.12);
  }
}
```

**Step 4: Verify dev server starts**

Run: `cd frontend && npm run dev`
Expected: Vite dev server starts on http://localhost:5173

**Step 5: Commit**

```bash
git add frontend/
git commit -m "feat: scaffold React frontend with Tailwind v4 and Liquid Glass CSS"
```

---

## Task 9: Frontend Components - GlassPanel + UrlInput

**Files:**
- Create: `frontend/src/components/GlassPanel.tsx`
- Create: `frontend/src/components/UrlInput.tsx`
- Create: `frontend/src/hooks/useApi.ts`

**Step 1: Create API hook**

```typescript
// frontend/src/hooks/useApi.ts
const API_BASE = "/api";

export async function convertUrl(url: string) {
  const res = await fetch(`${API_BASE}/convert/url`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url }),
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function convertFile(file: File) {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`${API_BASE}/convert/file`, {
    method: "POST",
    body: form,
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function searchChunks(query: string, topK = 3) {
  const res = await fetch(`${API_BASE}/search`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query, top_k: topK }),
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function listDocuments() {
  const res = await fetch(`${API_BASE}/documents`);
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function getDocument(id: string) {
  const res = await fetch(`${API_BASE}/documents/${id}`);
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function getChunks(docId: string) {
  const res = await fetch(`${API_BASE}/documents/${docId}/chunks`);
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function deleteDocument(id: string) {
  const res = await fetch(`${API_BASE}/documents/${id}`, { method: "DELETE" });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}
```

**Step 2: Create GlassPanel component**

```tsx
// frontend/src/components/GlassPanel.tsx
import { motion } from "framer-motion";
import { type ReactNode } from "react";

type Props = {
  children: ReactNode;
  className?: string;
  variant?: "panel" | "deep" | "card";
};

export function GlassPanel({ children, className = "", variant = "panel" }: Props) {
  const baseClass = variant === "card" ? "glass-card" : variant === "deep" ? "glass-deep" : "glass-panel";
  return (
    <motion.div
      className={`${baseClass} p-6 ${className}`}
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, ease: "easeOut" }}
    >
      {children}
    </motion.div>
  );
}
```

**Step 3: Create UrlInput component**

```tsx
// frontend/src/components/UrlInput.tsx
import { useState } from "react";
import { convertUrl } from "../hooks/useApi";

type Props = { onConverted: () => void };

export function UrlInput({ onConverted }: Props) {
  const [url, setUrl] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!url.trim()) return;
    setLoading(true);
    setError("");
    try {
      await convertUrl(url);
      setUrl("");
      onConverted();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Conversion failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="flex gap-3 items-center">
      <input
        type="url"
        value={url}
        onChange={(e) => setUrl(e.target.value)}
        placeholder="https://docs.example.com/api"
        className="glass-input flex-1 px-4 py-3 text-sm"
        disabled={loading}
      />
      <button
        type="submit"
        disabled={loading || !url.trim()}
        className="glass-card px-6 py-3 text-sm font-medium cursor-pointer
                   disabled:opacity-40 disabled:cursor-not-allowed"
      >
        {loading ? "..." : "Go"}
      </button>
      {error && <span className="text-red-400 text-xs">{error}</span>}
    </form>
  );
}
```

**Step 4: Commit**

```bash
git add frontend/src/
git commit -m "feat: add GlassPanel, UrlInput components and API hooks"
```

---

## Task 10: Frontend Components - FileDropzone + DocumentList

**Files:**
- Create: `frontend/src/components/FileDropzone.tsx`
- Create: `frontend/src/components/DocumentList.tsx`

**Step 1: Create FileDropzone**

```tsx
// frontend/src/components/FileDropzone.tsx
import { useCallback, useState } from "react";
import { useDropzone } from "react-dropzone";
import { convertFile } from "../hooks/useApi";

type Props = { onConverted: () => void };

export function FileDropzone({ onConverted }: Props) {
  const [loading, setLoading] = useState(false);

  const onDrop = useCallback(async (files: File[]) => {
    setLoading(true);
    for (const file of files) {
      await convertFile(file);
    }
    setLoading(false);
    onConverted();
  }, [onConverted]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({ onDrop });

  return (
    <div
      {...getRootProps()}
      className={`glass-deep border-2 border-dashed p-8 text-center cursor-pointer
                  transition-all duration-300
                  ${isDragActive ? "border-blue-400/50 bg-blue-400/5" : "border-white/20"}`}
    >
      <input {...getInputProps()} />
      <p className="text-sm opacity-60">
        {loading ? "Converting..." : isDragActive
          ? "Drop files here"
          : "Drag & drop files or click to browse"}
      </p>
      <p className="text-xs opacity-40 mt-1">PDF, DOCX, XLSX, PPTX, HTML, CSV, TXT</p>
    </div>
  );
}
```

**Step 2: Create DocumentList**

```tsx
// frontend/src/components/DocumentList.tsx
import { motion } from "framer-motion";
import { deleteDocument } from "../hooks/useApi";

type Doc = {
  id: string;
  source_type: string;
  source: string;
  title: string | null;
  created_at: string;
};

type Props = {
  documents: Doc[];
  selected: string | null;
  onSelect: (id: string) => void;
  onRefresh: () => void;
};

export function DocumentList({ documents, selected, onSelect, onRefresh }: Props) {
  async function handleDelete(e: React.MouseEvent, id: string) {
    e.stopPropagation();
    await deleteDocument(id);
    onRefresh();
  }

  return (
    <div className="space-y-2 max-h-[50vh] overflow-y-auto pr-1">
      {documents.length === 0 && (
        <p className="text-xs opacity-40 text-center py-4">No documents yet</p>
      )}
      {documents.map((doc) => (
        <motion.div
          key={doc.id}
          className={`glass-card p-3 cursor-pointer flex justify-between items-center
                      ${selected === doc.id ? "ring-1 ring-blue-400/30" : ""}`}
          onClick={() => onSelect(doc.id)}
          whileHover={{ scale: 1.01 }}
          whileTap={{ scale: 0.99 }}
        >
          <div className="min-w-0">
            <p className="text-sm font-medium truncate">{doc.title || doc.source}</p>
            <p className="text-xs opacity-50">
              {doc.source_type === "url" ? "URL" : "File"}
            </p>
          </div>
          <button
            onClick={(e) => handleDelete(e, doc.id)}
            className="text-xs opacity-30 hover:opacity-80 ml-2 shrink-0"
          >
            x
          </button>
        </motion.div>
      ))}
    </div>
  );
}
```

**Step 3: Commit**

```bash
git add frontend/src/components/
git commit -m "feat: add FileDropzone and DocumentList components"
```

---

## Task 11: Frontend Components - SearchBar + MarkdownPreview

**Files:**
- Create: `frontend/src/components/SearchBar.tsx`
- Create: `frontend/src/components/MarkdownPreview.tsx`

**Step 1: Create SearchBar**

```tsx
// frontend/src/components/SearchBar.tsx
import { useState } from "react";
import { searchChunks } from "../hooks/useApi";

type Chunk = {
  id: string;
  content: string;
  distance: number | null;
};

type Props = { onResults: (chunks: Chunk[]) => void };

export function SearchBar({ onResults }: Props) {
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSearch(e: React.FormEvent) {
    e.preventDefault();
    if (!query.trim()) return;
    setLoading(true);
    const results = await searchChunks(query, 5);
    onResults(results);
    setLoading(false);
  }

  return (
    <form onSubmit={handleSearch} className="flex gap-2">
      <input
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        placeholder="Semantic search across all documents..."
        className="glass-input flex-1 px-4 py-2 text-sm"
      />
      <button
        type="submit"
        disabled={loading}
        className="glass-card px-4 py-2 text-sm cursor-pointer disabled:opacity-40"
      >
        {loading ? "..." : "Search"}
      </button>
    </form>
  );
}
```

**Step 2: Create MarkdownPreview**

```tsx
// frontend/src/components/MarkdownPreview.tsx
import ReactMarkdown from "react-markdown";
import rehypeHighlight from "rehype-highlight";

type Props = {
  markdown: string;
  chunks?: { id: string; content: string; distance?: number | null }[];
};

export function MarkdownPreview({ markdown, chunks }: Props) {
  function copyToClipboard(text: string) {
    navigator.clipboard.writeText(text);
  }

  if (chunks && chunks.length > 0) {
    return (
      <div className="space-y-3">
        {chunks.map((chunk) => (
          <div key={chunk.id} className="glass-card p-4">
            <div className="flex justify-between items-center mb-2">
              {chunk.distance != null && (
                <span className="text-xs opacity-50">
                  Score: {(1 - chunk.distance).toFixed(2)}
                </span>
              )}
              <button
                onClick={() => copyToClipboard(chunk.content)}
                className="text-xs opacity-50 hover:opacity-100"
              >
                Copy
              </button>
            </div>
            <div className="prose prose-sm prose-invert max-w-none text-sm opacity-80">
              <ReactMarkdown rehypePlugins={[rehypeHighlight]}>
                {chunk.content}
              </ReactMarkdown>
            </div>
          </div>
        ))}
      </div>
    );
  }

  return (
    <div>
      <div className="flex justify-end mb-2">
        <button
          onClick={() => copyToClipboard(markdown)}
          className="glass-card px-3 py-1 text-xs cursor-pointer"
        >
          Copy All
        </button>
      </div>
      <div className="prose prose-sm prose-invert max-w-none">
        <ReactMarkdown rehypePlugins={[rehypeHighlight]}>
          {markdown}
        </ReactMarkdown>
      </div>
    </div>
  );
}
```

**Step 3: Commit**

```bash
git add frontend/src/components/
git commit -m "feat: add SearchBar and MarkdownPreview components"
```

---

## Task 12: Frontend - App Assembly

**Files:**
- Modify: `frontend/src/App.tsx`

**Step 1: Assemble the full app**

```tsx
// frontend/src/App.tsx
import { useEffect, useState } from "react";
import { GlassPanel } from "./components/GlassPanel";
import { UrlInput } from "./components/UrlInput";
import { FileDropzone } from "./components/FileDropzone";
import { DocumentList } from "./components/DocumentList";
import { SearchBar } from "./components/SearchBar";
import { MarkdownPreview } from "./components/MarkdownPreview";
import { listDocuments, getDocument, getChunks } from "./hooks/useApi";

type Doc = {
  id: string;
  source_type: string;
  source: string;
  title: string | null;
  created_at: string;
};

type Chunk = {
  id: string;
  content: string;
  distance: number | null;
};

export default function App() {
  const [documents, setDocuments] = useState<Doc[]>([]);
  const [selected, setSelected] = useState<string | null>(null);
  const [markdown, setMarkdown] = useState("");
  const [searchResults, setSearchResults] = useState<Chunk[] | null>(null);

  async function refreshDocs() {
    const docs = await listDocuments();
    setDocuments(docs);
  }

  useEffect(() => { refreshDocs(); }, []);

  async function handleSelect(id: string) {
    setSelected(id);
    setSearchResults(null);
    const doc = await getDocument(id);
    setMarkdown(doc.full_markdown);
  }

  function handleSearchResults(chunks: Chunk[]) {
    setSearchResults(chunks);
    setSelected(null);
  }

  return (
    <div className="mesh-bg min-h-screen p-6 text-white">
      <div className="max-w-7xl mx-auto space-y-6">
        {/* Header */}
        <h1 className="text-2xl font-light tracking-wide opacity-80">
          MarkItDown Pro
        </h1>

        {/* Input Area */}
        <GlassPanel>
          <UrlInput onConverted={refreshDocs} />
          <div className="my-4 flex items-center gap-4">
            <div className="h-px flex-1 bg-white/10" />
            <span className="text-xs opacity-30">or</span>
            <div className="h-px flex-1 bg-white/10" />
          </div>
          <FileDropzone onConverted={refreshDocs} />
        </GlassPanel>

        {/* Content Area */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Documents */}
          <GlassPanel className="lg:col-span-1">
            <SearchBar onResults={handleSearchResults} />
            <div className="mt-4">
              <DocumentList
                documents={documents}
                selected={selected}
                onSelect={handleSelect}
                onRefresh={refreshDocs}
              />
            </div>
          </GlassPanel>

          {/* Preview */}
          <GlassPanel variant="deep" className="lg:col-span-2 max-h-[70vh] overflow-y-auto">
            {searchResults ? (
              <MarkdownPreview markdown="" chunks={searchResults} />
            ) : markdown ? (
              <MarkdownPreview markdown={markdown} />
            ) : (
              <p className="text-sm opacity-30 text-center py-12">
                Select a document or search to preview
              </p>
            )}
          </GlassPanel>
        </div>
      </div>
    </div>
  );
}
```

**Step 2: Verify frontend renders**

Run: `cd frontend && npm run dev`
Open: http://localhost:5173
Expected: Liquid Glass UI renders with input area and empty document list

**Step 3: Commit**

```bash
git add frontend/src/App.tsx
git commit -m "feat: assemble full App with all components"
```

---

## Task 13: Integration Test - Full E2E Flow

**Step 1: Start both servers**

Terminal 1:
```bash
cd backend && .venv/bin/uvicorn app.main:app --port 8000 --reload
```

Terminal 2:
```bash
cd frontend && npm run dev
```

**Step 2: Manual E2E test checklist**

- [ ] Open http://localhost:5173
- [ ] Enter `https://example.com` and click Go
- [ ] Verify document appears in list
- [ ] Click document, verify markdown preview
- [ ] Search "example domain", verify chunk results appear
- [ ] Upload a .txt file, verify it converts
- [ ] Delete a document, verify it disappears

**Step 3: Fix any issues found**

**Step 4: Commit any fixes**

```bash
git add -A
git commit -m "fix: integration test fixes"
```

---

## Task 14: MCP Server Configuration for Claude Code

**Files:**
- Modify: User's `~/.claude/mcp_servers.json` (manual step)

**Step 1: Document MCP configuration**

Add to `~/.claude/mcp_servers.json`:
```json
{
  "markitdown-pro": {
    "command": "/Users/giulianofalco/Desktop/markitdown/backend/.venv/bin/python",
    "args": ["/Users/giulianofalco/Desktop/markitdown/backend/mcp_server.py"],
    "env": {
      "MARKITDOWN_DB": "/Users/giulianofalco/Desktop/markitdown/backend/data.db"
    }
  }
}
```

**Step 2: Verify MCP server works in Claude Code**

- Restart Claude Code
- Check that `convert_and_store`, `search_chunks`, `list_documents` tools appear
- Test: `convert_and_store("https://example.com")`
- Test: `search_chunks("example")`
- Test: `list_documents()`

**Step 3: Commit documentation**

```bash
echo "See docs/plans/2026-03-03-markitdown-pro-design.md for MCP config" > backend/MCP_SETUP.md
git add backend/MCP_SETUP.md
git commit -m "docs: add MCP server setup reference"
```

---

## Summary

| Task | Component | Est. Files |
|------|-----------|-----------|
| 1 | Backend scaffolding | 3 |
| 2 | Storage layer (SQLite + sqlite-vec) | 2 |
| 3 | Chunker service | 2 |
| 4 | Converter service (MarkItDown + Crawl4AI) | 2 |
| 5 | Pydantic models | 1 |
| 6 | REST API endpoints | 5 |
| 7 | MCP server | 1 |
| 8 | Frontend scaffolding | ~10 |
| 9 | GlassPanel + UrlInput + API hooks | 3 |
| 10 | FileDropzone + DocumentList | 2 |
| 11 | SearchBar + MarkdownPreview | 2 |
| 12 | App assembly | 1 |
| 13 | Integration testing | 0 |
| 14 | MCP configuration | 1 |
