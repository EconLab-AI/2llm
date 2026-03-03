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
