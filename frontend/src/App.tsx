// frontend/src/App.tsx
import { useEffect, useState } from "react";
import { GlassPanel } from "./components/GlassPanel";
import { UrlInput } from "./components/UrlInput";
import { FileDropzone } from "./components/FileDropzone";
import { DocumentList } from "./components/DocumentList";
import { SearchBar } from "./components/SearchBar";
import { MarkdownPreview } from "./components/MarkdownPreview";
import { listDocuments, getDocument } from "./hooks/useApi";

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
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function refreshDocs() {
    try {
      const docs = await listDocuments();
      setDocuments(docs);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load documents");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { refreshDocs(); }, []);

  async function handleSelect(id: string) {
    setSelected(id);
    setSearchResults(null);
    try {
      const doc = await getDocument(id);
      setMarkdown(doc.full_markdown);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load document");
    }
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
        {loading && <p className="text-sm opacity-40 text-center">Loading...</p>}
        {error && <p className="text-red-400 text-sm text-center py-2">{error}</p>}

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
