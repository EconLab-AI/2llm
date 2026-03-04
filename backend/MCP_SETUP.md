# MCP Server Setup for Claude Code

## Configuration

Add to your Claude Code MCP settings (`~/.claude/mcp_servers.json` or via Claude Code settings):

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

## Available Tools

| Tool | Description | Token Impact |
|------|------------|-------------|
| `convert_and_store` | Convert URL or file path to markdown, chunk and store | One-time, returns summary |
| `search_chunks` | Semantic search over stored chunks (top-k) | ~500-1500 tokens (top 3) |
| `list_documents` | List all stored documents | ~200 tokens |

## Usage Examples

```
# In Claude Code, the tools are available as:
convert_and_store("https://docs.stripe.com/api")
search_chunks("authentication flow", top_k=3)
list_documents()
```
