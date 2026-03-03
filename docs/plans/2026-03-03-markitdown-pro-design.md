# MarkItDown Pro - Design Document

**Datum:** 2026-03-03
**Status:** Approved
**Zielgruppe:** Internes Developer-Tool (lokal)

---

## Produktvision

Kombiniert **MarkItDown** (Datei-Konvertierung) und **Crawl4AI** (Web-Crawling) in einem einzigen Tool mit minimaler UI. Konvertiert Webseiten und Dokumente in LLM-optimiertes Markdown, speichert Inhalte als semantische Chunks, und stellt diese ueber einen MCP-Server fuer Claude Code bereit - mit ~97% Token-Reduktion gegenueber Volltext.

## Architektur

### Monolith-Ansatz (Single Process)

```
FastAPI Server (ein Prozess)
├── REST API (/api/*)
│   ├── POST /convert/url    → Crawl4AI → Chunk → Store
│   ├── POST /convert/file   → MarkItDown → Chunk → Store
│   ├── POST /search         → sqlite-vec Semantic Search
│   ├── GET  /documents      → Liste aller Dokumente
│   ├── GET  /documents/{id} → Volltext Markdown
│   ├── GET  /documents/{id}/chunks → Chunks eines Dokuments
│   └── DELETE /documents/{id}
├── Background Tasks (Crawl4AI Jobs)
└── SQLite + sqlite-vec (embedded)

MCP Server (separater Prozess, stdio-Modus, gleiche DB)
├── convert_and_store(source: str)
├── search_chunks(query: str, top_k: int)
└── list_documents()

React Frontend (Vite Dev Server)
├── URL Input + Go Button
├── Drag & Drop File Upload
├── Dokumentenliste mit Suche
└── Markdown Preview + Copy
```

### Datenfluss

1. User gibt URL ein oder laedt Datei hoch
2. URL → Crawl4AI, Datei → MarkItDown
3. Rohinhalt → Markdown
4. Markdown → semantische Chunks (~500-1000 Token)
5. Chunks → Embedding (all-MiniLM-L6-v2, 384 Dimensionen)
6. Chunks + Vektoren → SQLite + sqlite-vec
7. Abruf via MCP oder UI: semantische Suche → Top-K Chunks

### Token-Spar-Mechanismus

Claude Code fragt per MCP nur relevante Chunks ab statt ganze Dokumente:
- Suchanfrage → sqlite-vec Cosine Similarity → Top 3 Chunks (~1500 Tokens)
- Statt ~50.000 Tokens (ganzes Dokument) = ~97% Reduktion

## Datenmodell

```sql
CREATE TABLE documents (
    id          TEXT PRIMARY KEY,  -- UUID
    source_type TEXT NOT NULL,     -- 'url' | 'file'
    source      TEXT NOT NULL,     -- URL oder Dateiname
    title       TEXT,
    full_markdown TEXT NOT NULL,
    metadata    TEXT,              -- JSON
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE chunks (
    id          TEXT PRIMARY KEY,
    document_id TEXT NOT NULL REFERENCES documents(id),
    content     TEXT NOT NULL,
    chunk_index INTEGER NOT NULL,
    token_count INTEGER,
    embedding   FLOAT[384],       -- sqlite-vec
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

## UI Design: Apple Liquid Glass (iOS 26)

### Design-Sprache

- **Glasmorphismus:** Halbtransparente Panels mit Backdrop-Blur
- **Tiefe:** Mehrere Glasebenen mit unterschiedlicher Opazitaet
- **3D-Effekte:** Subtle Perspective-Transforms auf Cards bei Hover
- **Animationen:** Smooth Transitions, Mesh-Gradient Background
- **Farbpalette:** Weiss/Grau-Toene mit Akzent-Gradient, Dark Mode Support

### Layout

Single-Page mit drei Bereichen:
1. **Input Area (oben):** URL-Textfeld + Drag&Drop Zone
2. **Documents (links):** Gefilterte Liste mit semantischer Suche
3. **Preview (rechts):** Markdown Rendering + Chunk-Ansicht + Copy

### CSS-Basis

```css
.glass-panel {
  backdrop-filter: blur(40px);
  background: rgba(255,255,255,0.2);
  border: 1px solid rgba(255,255,255,0.3);
  border-radius: 24px;
  box-shadow: 0 8px 32px rgba(0,0,0,0.08);
}

.glass-card:hover {
  transform: perspective(1000px) rotateX(1deg) rotateY(-1deg);
  box-shadow: 0 20px 60px rgba(0,0,0,0.12);
}

.mesh-bg {
  background: linear-gradient(135deg, #667eea33, #764ba233, #f093fb22);
  animation: mesh-shift 20s ease infinite;
}
```

## Tech Stack

### Backend (Python)
- FastAPI + uvicorn
- markitdown (Microsoft, Datei-Konvertierung)
- crawl4ai (Web-Crawling)
- sqlite-vec (Vektor-Suche)
- sentence-transformers (all-MiniLM-L6-v2 fuer Embeddings)
- mcp SDK (MCP Server)

### Frontend (React)
- React + Vite + TypeScript
- Tailwind CSS v4
- Framer Motion (Liquid Animationen, 3D)
- react-dropzone (File Upload)
- react-markdown + rehype-highlight (Preview)

## MCP Integration in Claude Code

```json
// ~/.claude/mcp_servers.json
{
  "markitdown-pro": {
    "command": "python",
    "args": ["-m", "markitdown_pro.mcp_server"],
    "env": {
      "MARKITDOWN_DB": "~/.markitdown-pro/data.db"
    }
  }
}
```

### Verfuegbare MCP Tools

| Tool | Beschreibung | Token-Impact |
|------|-------------|-------------|
| `convert_and_store` | URL/Pfad konvertieren + speichern | Einmalig, Return: Zusammenfassung |
| `search_chunks` | Semantische Suche, Top-K Chunks | ~500-1500 Tokens (Top 3) |
| `list_documents` | Alle Dokumente auflisten | ~200 Tokens |

## Projektstruktur

```
markitdown/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI App
│   │   ├── api/
│   │   │   ├── convert.py       # /api/convert/* Endpoints
│   │   │   ├── search.py        # /api/search
│   │   │   └── documents.py     # /api/documents/*
│   │   ├── services/
│   │   │   ├── converter.py     # MarkItDown + Crawl4AI Wrapper
│   │   │   ├── chunker.py       # Text Splitting + Embedding
│   │   │   └── storage.py       # SQLite + sqlite-vec
│   │   └── models.py            # Pydantic Models
│   ├── mcp_server.py            # Standalone MCP Server
│   ├── pyproject.toml
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── components/
│   │   │   ├── UrlInput.tsx
│   │   │   ├── FileDropzone.tsx
│   │   │   ├── DocumentList.tsx
│   │   │   ├── SearchBar.tsx
│   │   │   ├── MarkdownPreview.tsx
│   │   │   └── GlassPanel.tsx   # Reusable Glass Component
│   │   ├── hooks/
│   │   │   └── useApi.ts
│   │   └── styles/
│   │       └── glass.css
│   ├── package.json
│   ├── tailwind.config.ts
│   └── vite.config.ts
└── docs/
    └── plans/
        └── 2026-03-03-markitdown-pro-design.md
```
