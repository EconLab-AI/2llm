# 2LLM - MarkItDown Pro

**Webseiten und Dokumente in LLM-optimiertes Markdown konvertieren, intelligent chunken und per semantischer Suche abrufen.**

Kombiniert [Microsoft MarkItDown](https://github.com/microsoft/markitdown) (Datei-Konvertierung) mit [Crawl4AI](https://github.com/unclecode/crawl4ai) (Web-Crawling) in einem einzigen Tool mit minimaler UI und MCP-Server fuer Claude Code.

---

## Das Problem

Wer mit LLMs wie Claude arbeitet, kennt das: Man will externe Informationen nutzen - API-Dokumentationen, PDFs, Specs, Excel-Tabellen - aber:

- **Ganzes Dokument reinkopieren?** Verschwendet ~50.000 Tokens fuer ein 50-seitiges Dokument
- **Manuell relevante Teile suchen?** Zeitaufwand, fehleranfaellig
- **Jedes Mal neu konvertieren?** Redundante Arbeit

## Die Loesung

2LLM konvertiert einmalig, speichert intelligent und liefert auf Abruf nur die relevanten Passagen:

```
Dokument/URL  →  Markdown  →  Chunks (~500 Tokens)  →  Vektor-Embeddings  →  SQLite
                                                                                 ↓
                                         Claude Code fragt: "Wie funktioniert Auth?"
                                                                                 ↓
                                              Semantische Suche → Top 3 Chunks (~1.500 Tokens)
                                                                                 ↓
                                                              ~97% Token-Ersparnis
```

---

## Features

### Dokumenten-Konvertierung
- **Webseiten:** Vollstaendiges Browser-Rendering mit Chromium (JavaScript, SPAs, dynamische Inhalte)
- **PDF:** Text-Extraktion mit pdfminer
- **Office:** Word (.docx), PowerPoint (.pptx), Excel (.xlsx), Outlook (.msg)
- **Daten:** CSV, JSON, XML, Plain Text
- **Sonstiges:** HTML, RSS, EPub, ZIP-Archive (rekursiv)

### Intelligentes Chunking
- Semantische Aufteilung nach Absaetzen und Saetzen
- Konfigurierbarer `max_tokens`-Parameter (Standard: 500)
- Automatische Token-Zaehlung pro Chunk
- Vektor-Embeddings mit `all-MiniLM-L6-v2` (384 Dimensionen)

### Semantische Suche
- SQLite + sqlite-vec fuer schnelle Vektor-Aehnlichkeitssuche
- Cosine-Similarity Ranking
- Top-K Ergebnisse mit Relevanz-Score
- Suche ueber alle gespeicherten Dokumente hinweg

### MCP-Server fuer Claude Code
- 3 Tools mit minimalem Token-Footprint
- Stdio-Transport (Standard fuer Claude Code)
- Teilt die gleiche Datenbank mit der Web-UI

### Liquid Glass UI
- Apple iOS 26 inspiriertes Glasmorphismus-Design
- Backdrop-Blur, 3D-Hover-Effekte, animierter Mesh-Gradient-Hintergrund
- Dark Mode Unterstuetzung
- URL-Eingabe + Drag & Drop fuer Dateien
- Echtzeit Markdown-Preview mit Syntax-Highlighting

---

## Schnellstart

### Voraussetzungen

- Python 3.12+
- Node.js 18+
- Chromium (wird von Crawl4AI/Playwright benoetigt)

### Installation

```bash
# Repository klonen
git clone https://github.com/EconLab-AI/2llm.git
cd 2llm

# Backend installieren
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Playwright Browser installieren (fuer Crawl4AI)
playwright install chromium

# Embedding-Modell wird beim ersten Start automatisch heruntergeladen (~80MB)

# Frontend installieren
cd ../frontend
npm install
```

### Starten

```bash
# Terminal 1: Backend
cd backend
source .venv/bin/activate
uvicorn app.main:app --port 8000 --reload

# Terminal 2: Frontend
cd frontend
npm run dev
```

Oeffne http://localhost:5173 im Browser.

### MCP-Server fuer Claude Code

Fuege folgendes zu deiner Claude Code MCP-Konfiguration hinzu (`~/.claude/mcp_servers.json`):

```json
{
  "markitdown-pro": {
    "command": "/absoluter/pfad/zu/2llm/backend/.venv/bin/python",
    "args": ["/absoluter/pfad/zu/2llm/backend/mcp_server.py"],
    "env": {
      "MARKITDOWN_DB": "/absoluter/pfad/zu/2llm/backend/data.db"
    }
  }
}
```

Nach Neustart von Claude Code stehen drei Tools zur Verfuegung:

| Tool | Beschreibung | Token-Verbrauch |
|------|-------------|-----------------|
| `convert_and_store(source)` | URL oder Dateipfad konvertieren und speichern | Einmalig, Rueckgabe: Zusammenfassung |
| `search_chunks(query, top_k)` | Semantische Suche ueber alle Chunks | ~500-1.500 Tokens (Top 3) |
| `list_documents()` | Alle gespeicherten Dokumente auflisten | ~200 Tokens |

**Beispiel in Claude Code:**
```
> Konvertiere die Stripe API Docs
→ convert_and_store("https://docs.stripe.com/api")
→ "Stored 'Stripe API Reference' (47 chunks, id=abc-123)"

> Wie funktioniert die Authentifizierung?
→ search_chunks("Stripe API authentication", top_k=3)
→ [3 relevante Chunks, ~1.500 Tokens statt ~50.000]
```

---

## Architektur

```
┌─────────────────────────────────────────────────────────┐
│                    FastAPI Server (:8000)                │
│                                                         │
│  ┌──────────────┐  ┌──────────────┐  ┌───────────────┐ │
│  │ /api/convert │  │ /api/search  │  │ /api/documents│ │
│  │  POST /url   │  │  POST /      │  │ GET / DELETE   │ │
│  │  POST /file  │  │              │  │ GET /{id}      │ │
│  └──────┬───────┘  └──────┬───────┘  └───────┬───────┘ │
│         │                  │                  │         │
│  ┌──────▼──────────────────▼──────────────────▼──────┐  │
│  │              Service Layer                        │  │
│  │  Converter (MarkItDown + Crawl4AI)                │  │
│  │  Chunker (Text-Splitting + Sentence Transformers) │  │
│  │  Storage (SQLite + sqlite-vec)                    │  │
│  └───────────────────────┬───────────────────────────┘  │
│                          │                              │
│            ┌─────────────▼─────────────────┐            │
│            │  SQLite + sqlite-vec          │            │
│            │  documents | chunks | vectors │            │
│            └───────────────────────────────┘            │
└─────────────────────────────────────────────────────────┘

┌──────────────────────────┐    ┌──────────────────────────┐
│  React Frontend (:5173)  │    │  MCP Server (stdio)      │
│  Liquid Glass UI         │    │  Fuer Claude Code        │
│  Vite + Tailwind v4      │    │  Gleiche SQLite DB       │
└──────────────────────────┘    └──────────────────────────┘
```

### Datenmodell

```sql
-- Quelldokumente (URL oder hochgeladene Datei)
documents (id, source_type, source, title, full_markdown, metadata, created_at)

-- Chunks mit Vektor-Embeddings fuer semantische Suche
chunks (id, document_id, content, chunk_index, token_count)
chunk_embeddings (chunk_id, embedding[384])  -- sqlite-vec Virtual Table
```

---

## API-Referenz

### Konvertierung

**URL konvertieren:**
```bash
curl -X POST http://localhost:8000/api/convert/url \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com"}'
```

**Datei hochladen:**
```bash
curl -X POST http://localhost:8000/api/convert/file \
  -F "file=@dokument.pdf"
```

**Antwort:**
```json
{
  "document_id": "550e8400-e29b-41d4-a716-446655440000",
  "title": "Example Domain",
  "chunk_count": 3,
  "message": "Converted and stored"
}
```

### Semantische Suche

```bash
curl -X POST http://localhost:8000/api/search \
  -H "Content-Type: application/json" \
  -d '{"query": "Authentifizierung", "top_k": 3}'
```

**Antwort:**
```json
[
  {
    "id": "chunk-uuid",
    "document_id": "doc-uuid",
    "content": "## Authentication\nTo authenticate with the API...",
    "chunk_index": 5,
    "token_count": 487,
    "distance": 0.23
  }
]
```

### Dokumente verwalten

```bash
# Alle auflisten
curl http://localhost:8000/api/documents

# Einzelnes Dokument (mit vollem Markdown)
curl http://localhost:8000/api/documents/{id}

# Chunks eines Dokuments
curl http://localhost:8000/api/documents/{id}/chunks

# Loeschen
curl -X DELETE http://localhost:8000/api/documents/{id}
```

---

## Projektstruktur

```
2llm/
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI App + Lifespan
│   │   ├── models.py               # Pydantic Request/Response Models
│   │   ├── api/
│   │   │   ├── convert.py          # POST /api/convert/url, /api/convert/file
│   │   │   ├── search.py           # POST /api/search
│   │   │   └── documents.py        # GET/DELETE /api/documents
│   │   └── services/
│   │       ├── converter.py        # MarkItDown + Crawl4AI Wrapper
│   │       ├── chunker.py          # Text-Splitting + Embedding-Erzeugung
│   │       └── storage.py          # SQLite + sqlite-vec Datenbankschicht
│   ├── mcp_server.py               # Standalone MCP Server (stdio)
│   ├── tests/                      # 18 Tests (pytest)
│   │   ├── test_storage.py         # 5 Tests: CRUD, Vektor-Suche, Kaskaden-Loeschung
│   │   ├── test_chunker.py         # 4 Tests: Splitting, Embedding-Dimensionen
│   │   ├── test_converter.py       # 5 Tests: Datei + URL Konvertierung
│   │   └── test_api.py             # 4 Tests: Endpoint-Integration
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── App.tsx                 # Haupt-App (State, Layout, Routing)
│   │   ├── components/
│   │   │   ├── GlassPanel.tsx      # Wiederverwendbare Glass-Komponente
│   │   │   ├── UrlInput.tsx        # URL-Eingabe mit Loading-State
│   │   │   ├── FileDropzone.tsx    # Drag & Drop Upload
│   │   │   ├── DocumentList.tsx    # Dokumentenliste mit Selektion
│   │   │   ├── SearchBar.tsx       # Semantische Suche
│   │   │   └── MarkdownPreview.tsx # Markdown-Rendering + Copy
│   │   ├── hooks/useApi.ts         # 7 API-Client-Funktionen
│   │   └── styles/glass.css        # Liquid Glass CSS (Light + Dark Mode)
│   ├── package.json
│   └── vite.config.ts              # Vite + Tailwind v4 + API Proxy
└── docs/plans/                     # Design- und Implementierungs-Dokumente
```

---

## Tech Stack

### Backend
| Technologie | Version | Zweck |
|-------------|---------|-------|
| Python | >= 3.12 | Runtime |
| FastAPI | >= 0.115 | Web-Framework |
| MarkItDown | >= 0.1.0 | Datei → Markdown (Microsoft) |
| Crawl4AI | >= 0.8.0 | Web → Markdown (Playwright/Chromium) |
| sentence-transformers | >= 3.0 | Embedding-Modell (all-MiniLM-L6-v2, 384 Dim.) |
| SQLite + sqlite-vec | >= 0.1.0 | Datenbank + Vektor-Suche |
| FastMCP | >= 1.0.0 | MCP Server SDK |

### Frontend
| Technologie | Version | Zweck |
|-------------|---------|-------|
| React | 19.2 | UI-Framework |
| Vite | 7.3 | Build-Tool + Dev-Server |
| Tailwind CSS | 4.2 | Utility-First CSS |
| Framer Motion | 12.34 | Animationen + 3D-Effekte |
| react-markdown | 10.1 | Markdown-Rendering |
| react-dropzone | 15.0 | Datei-Upload |

---

## Tests ausfuehren

```bash
cd backend
source .venv/bin/activate
pytest tests/ -v
```

**18 Tests** ueber 4 Test-Dateien:
- `test_storage.py` - Datenbank-Operationen, Vektor-Suche, kaskadierendes Loeschen
- `test_chunker.py` - Text-Splitting, Embedding-Dimensionen, Batch-Verarbeitung
- `test_converter.py` - Datei-Konvertierung, URL-Crawling, Titel-Extraktion
- `test_api.py` - Endpoint-Integration (Health, Convert, Search, Documents)

---

## Unterstuetzte Dateiformate

| Format | Extension | Methode |
|--------|-----------|---------|
| PDF | .pdf | pdfminer.six |
| Word | .docx | python-docx / mammoth |
| PowerPoint | .pptx | python-pptx |
| Excel | .xlsx | pandas |
| Outlook | .msg | olefile |
| HTML | .html | BeautifulSoup |
| CSV | .csv | pandas |
| JSON | .json | Direkt |
| XML | .xml | Direkt |
| Plain Text | .txt | Direkt |
| EPub | .epub | ebooklib |
| ZIP | .zip | Rekursive Verarbeitung |
| Webseiten | URL | Crawl4AI (Chromium) |

---

## Wie die Token-Ersparnis funktioniert

Ohne 2LLM:
```
Claude Code Context Window:
  [System Prompt: ~2.000 Tokens]
  [Ganzes Stripe API Dokument: ~50.000 Tokens]  ← verschwendet
  [Deine Frage: ~50 Tokens]
  [Antwort-Budget: ~2.000 Tokens]
```

Mit 2LLM:
```
Claude Code Context Window:
  [System Prompt: ~2.000 Tokens]
  [3 relevante Chunks: ~1.500 Tokens]  ← 97% gespart
  [Deine Frage: ~50 Tokens]
  [Antwort-Budget: ~50.000 Tokens]  ← mehr Platz fuer die Antwort
```

---

## Lizenz

MIT

---

## Entwickelt mit

- [Microsoft MarkItDown](https://github.com/microsoft/markitdown) - Datei-Konvertierung
- [Crawl4AI](https://github.com/unclecode/crawl4ai) - Web-Crawling
- [sqlite-vec](https://github.com/asg017/sqlite-vec) - Vektor-Suche in SQLite
- [Sentence Transformers](https://www.sbert.net/) - Embedding-Modelle
