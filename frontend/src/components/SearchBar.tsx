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
  const [error, setError] = useState("");

  async function handleSearch(e: React.FormEvent) {
    e.preventDefault();
    if (!query.trim()) return;
    setLoading(true);
    setError("");
    try {
      const results = await searchChunks(query, 5);
      onResults(results);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Search failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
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
      {error && <p className="text-red-400 text-xs mt-2">{error}</p>}
    </div>
  );
}
