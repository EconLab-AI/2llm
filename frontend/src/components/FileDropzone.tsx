import { useCallback, useState } from "react";
import { useDropzone } from "react-dropzone";
import { convertFile } from "../hooks/useApi";

type Props = { onConverted: () => void };

export function FileDropzone({ onConverted }: Props) {
  const [loading, setLoading] = useState(false);

  const onDrop = useCallback(async (files: File[]) => {
    setLoading(true);
    for (const file of files) {
      await convertFile(file);
    }
    setLoading(false);
    onConverted();
  }, [onConverted]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({ onDrop });

  return (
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
  );
}
