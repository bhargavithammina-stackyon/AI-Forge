import { Attachment } from "../../types/chat";

const API_BASE = import.meta.env.VITE_API_BASE || "http://127.0.0.1:8000";

type AttachmentRendererProps = {
  attachment: Attachment;
};

export function AttachmentRenderer({ attachment }: AttachmentRendererProps) {
  const { file_type, file_url, file_name } = attachment;
  const resolvedUrl = file_url.startsWith("http") ? file_url : `${API_BASE}${file_url}`;

  switch (file_type) {
    case "image":
      return (
        <div className="mt-2 max-w-sm">
          <img
            src={resolvedUrl}
            alt={file_name}
            className="max-h-72 w-full rounded-lg object-cover shadow-sm"
            loading="lazy"
          />
          <div className="mt-1 truncate text-xs text-slate-500">{file_name}</div>
        </div>
      );

    case "video":
      return (
        <div className="mt-2 max-w-sm">
          <video
            src={resolvedUrl}
            controls
            className="max-h-72 w-full rounded-lg shadow-sm"
          >
            Your browser does not support the video tag.
          </video>
          <div className="mt-1 truncate text-xs text-slate-500">{file_name}</div>
        </div>
      );

    case "code":
      return (
        <div className="mt-2">
          <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
            <div className="mb-2 flex items-center justify-between">
              <span className="text-xs font-semibold text-slate-600">Code:</span>
              <a
                href={resolvedUrl}
                download={file_name}
                className="text-xs text-sky-600 hover:underline"
              >
                Download
              </a>
            </div>
            <pre className="max-h-64 overflow-auto text-xs text-slate-700">
              <code>{/* Code content would be loaded via iframe or fetch */}</code>
            </pre>
            <div className="mt-2 truncate text-xs text-slate-500">{file_name}</div>
          </div>
        </div>
      );

    case "table":
      return (
        <div className="mt-2 max-w-full">
          <div className="rounded-lg border border-slate-200 bg-white p-3">
            <div className="mb-2 flex items-center justify-between">
              <span className="text-xs font-semibold text-slate-600">Table:</span>
              <a
                href={resolvedUrl}
                download={file_name}
                className="text-xs text-sky-600 hover:underline"
              >
                Download
              </a>
            </div>
            <div className="overflow-auto text-xs">
              {/* Table rendering would be done via CSV parser or similar */}
              <p className="text-slate-500">Preview not available - download to view</p>
            </div>
            <div className="mt-2 truncate text-xs text-slate-500">{file_name}</div>
          </div>
        </div>
      );

    case "pdf":
      return (
        <div className="mt-2 max-w-full">
          <div className="rounded-lg border border-slate-200 bg-white p-3">
            <div className="mb-2 flex items-center justify-between">
              <span className="text-xs font-semibold text-slate-600">PDF:</span>
              <a
                href={resolvedUrl}
                download={file_name}
                className="text-xs text-sky-600 hover:underline"
              >
                Download
              </a>
            </div>
            <div className="text-sm text-slate-700">Document uploaded and available for RAG.</div>
            <div className="mt-2 truncate text-xs text-slate-500">{file_name}</div>
          </div>
        </div>
      );

    case "formula":
      return (
        <div className="mt-2 rounded-lg border border-slate-200 bg-slate-50 p-3">
          <div className="mb-2 text-xs font-semibold text-slate-600">Formula:</div>
          <div className="text-sm text-slate-700">
            <code>{file_name}</code>
          </div>
        </div>
      );

    default:
      return (
        <div className="mt-2">
          <a
            href={resolvedUrl}
            download={file_name}
            className="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-sky-600 hover:bg-slate-100"
          >
            📎 {file_name}
          </a>
        </div>
      );
  }
}
