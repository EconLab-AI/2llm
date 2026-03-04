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
