"""MCP Server for MarkItDown Pro - runs as separate stdio process."""
import logging
import os
from mcp.server.fastmcp import FastMCP
from app.services.converter import Converter
from app.services.chunker import Chunker
from app.services.storage import Storage

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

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
    try:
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

        logger.info("MCP: Stored '%s' (%d chunks, id=%s)", result["title"], len(chunks), doc_id)
        return f"Stored '{result['title']}' ({len(chunks)} chunks, id={doc_id})"
    except Exception as e:
        logger.exception("MCP: Failed to convert and store %s", source)
        return f"Error: {e}"


@mcp.tool()
def search_chunks(query: str, top_k: int = 3) -> str:
    """Semantic search over all stored document chunks.

    Args:
        query: Natural language search query.
        top_k: Number of top results to return (default 3).
    """
    try:
        query_emb = chunker.embed(query)
        results = storage.search_chunks(query_emb, top_k=top_k)
        if not results:
            return "No matching chunks found."
        parts = []
        for r in results:
            parts.append(f"[score={1-r['distance']:.2f}] {r['content'][:500]}")
        return "\n---\n".join(parts)
    except Exception as e:
        logger.exception("MCP: Failed to search for query: %s", query)
        return f"Error: {e}"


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
