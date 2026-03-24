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
    if (!window.confirm("Delete this document?")) return;
    try {
      await deleteDocument(id);
      onRefresh();
    } catch {
      alert("Failed to delete document");
    }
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
