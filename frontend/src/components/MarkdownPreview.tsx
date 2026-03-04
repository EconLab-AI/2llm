import ReactMarkdown from "react-markdown";
import rehypeHighlight from "rehype-highlight";

type Props = {
  markdown: string;
  chunks?: { id: string; content: string; distance?: number | null }[];
};

export function MarkdownPreview({ markdown, chunks }: Props) {
  function copyToClipboard(text: string) {
    navigator.clipboard.writeText(text);
  }

  if (chunks && chunks.length > 0) {
    return (
      <div className="space-y-3">
        {chunks.map((chunk) => (
          <div key={chunk.id} className="glass-card p-4">
            <div className="flex justify-between items-center mb-2">
              {chunk.distance != null && (
                <span className="text-xs opacity-50">
                  Score: {(1 - chunk.distance).toFixed(2)}
                </span>
              )}
              <button
                onClick={() => copyToClipboard(chunk.content)}
                className="text-xs opacity-50 hover:opacity-100"
              >
                Copy
              </button>
            </div>
            <div className="prose prose-sm prose-invert max-w-none text-sm opacity-80">
              <ReactMarkdown rehypePlugins={[rehypeHighlight]}>
                {chunk.content}
              </ReactMarkdown>
            </div>
          </div>
        ))}
      </div>
    );
  }

  return (
    <div>
      <div className="flex justify-end mb-2">
        <button
          onClick={() => copyToClipboard(markdown)}
          className="glass-card px-3 py-1 text-xs cursor-pointer"
        >
          Copy All
        </button>
      </div>
      <div className="prose prose-sm prose-invert max-w-none">
        <ReactMarkdown rehypePlugins={[rehypeHighlight]}>
          {markdown}
        </ReactMarkdown>
      </div>
    </div>
  );
}
