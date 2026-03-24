import { useCallback, useState } from "react";
import { useDropzone } from "react-dropzone";
import { convertFile } from "../hooks/useApi";

type Props = { onConverted: () => void };

export function FileDropzone({ onConverted }: Props) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const onDrop = useCallback(async (files: File[]) => {
    setLoading(true);
    setError("");
    const errors: string[] = [];
    try {
      for (const file of files) {
        try {
          await convertFile(file);
        } catch (err) {
          errors.push(file.name + ": " + (err instanceof Error ? err.message : "Failed"));
        }
      }
      if (errors.length > 0) {
        setError("Failed: " + errors.join(", "));
      }
    } finally {
      setLoading(false);
      onConverted();
    }
  }, [onConverted]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({ onDrop });

  return (
    <div>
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
      {error && <p className="text-red-400 text-xs mt-2">{error}</p>}
    </div>
  );
}
