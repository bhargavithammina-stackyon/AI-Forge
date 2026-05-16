import { FormEvent, useRef, useState } from "react";
import { Attachment } from "../../types/chat";

type InputBarProps = {
  prompt: string;
  loading: boolean;
  canSend: boolean;
  attachments: Attachment[];
  onPromptChange: (value: string) => void;
  onSubmit: (event?: FormEvent) => Promise<void>;
  onGenerateImage: (event?: FormEvent) => Promise<void>;
  onAttachmentsChange: (attachments: Attachment[]) => void;
  onFileUpload: (file: File) => Promise<Attachment | null>;
  onUploadError?: (message: string) => void;
};

export function InputBar({
  prompt,
  loading,
  canSend,
  attachments,
  onPromptChange,
  onSubmit,
  onGenerateImage,
  onAttachmentsChange,
  onFileUpload,
  onUploadError,
}: InputBarProps) {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [dragActive, setDragActive] = useState(false);
  const [uploadingFiles, setUploadingFiles] = useState(false);

  const hasPDFs = attachments.some((a) => a.file_type === "pdf");
  const hasImages = attachments.some((a) => a.file_type === "image");

  const isImageRequest =
    prompt.toLowerCase().trim().startsWith("/image ") ||
    ["generate image", "generate an image", "create image", "create an image", "make an image", "draw ", "illustrate "].some((phrase) =>
      prompt.toLowerCase().includes(phrase)
    );

  const handleSubmit = async (event: FormEvent) => {
    if (isImageRequest) {
      await onGenerateImage(event);
      return;
    }
    await onSubmit(event);
  };

  const handleFileSelect = async (files: FileList | null) => {
    if (!files || files.length === 0) return;

    setUploadingFiles(true);
    const newAttachments: Attachment[] = [];

    for (let i = 0; i < files.length; i++) {
      const file = files[i];
      try {
        const attachment = await onFileUpload(file);
        if (attachment) {
          newAttachments.push(attachment);
        }
      } catch (error) {
        const message = error instanceof Error ? error.message : `Failed to upload ${file.name}`;
        onUploadError?.(message);
      }
    }

    setUploadingFiles(false);
    if (newAttachments.length > 0) {
      onAttachmentsChange([...attachments, ...newAttachments]);
    }
  };

  const handleDrag = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    handleFileSelect(e.dataTransfer.files);
  };

  const removeAttachment = (fileId: string) => {
    onAttachmentsChange(attachments.filter((a) => a.file_id !== fileId));
  };

  return (
    <form
      onSubmit={handleSubmit}
      className="border-t border-forest-900/10 bg-white/65 p-4 sm:p-5"
      onDragEnter={handleDrag}
      onDragLeave={handleDrag}
      onDragOver={handleDrag}
      onDrop={handleDrop}
    >
      {attachments.length > 0 && (
        <div className="mb-3 flex flex-wrap gap-2">
          {attachments.map((attachment) => {
            const icon = attachment.file_type === "pdf" ? "PDF" : attachment.file_type === "image" ? "IMG" : "FILE";
            return (
              <div
                key={attachment.file_id}
                className="flex items-center gap-2 rounded-full border border-forest-200 bg-forest-50 px-3 py-1.5 text-sm"
              >
                <span className="rounded bg-forest-200 px-1.5 py-0.5 text-[10px] font-bold uppercase text-forest-700">{icon}</span>
                <span className="truncate font-medium text-forest-700">{attachment.file_name}</span>
                <button
                  type="button"
                  onClick={() => removeAttachment(attachment.file_id)}
                  className="ml-1 text-forest-500 hover:text-forest-700"
                >
                  ✕
                </button>
              </div>
            );
          })}
        </div>
      )}

      {attachments.length > 0 && (
        <div className="mb-2 text-xs text-slate-600">
          {hasPDFs && "Document context ready: ask for summaries, extracts, and comparisons."}
          {hasImages && !hasPDFs && "Image attachments ready for analysis."}
        </div>
      )}

      <div className="grid gap-3 sm:grid-cols-[1fr_auto]">
        <div className="flex gap-2">
          <input
            ref={fileInputRef}
            type="file"
            multiple
            accept="image/*,video/*,.pdf,.csv,.xlsx,.xls,.py,.js,.ts,.java,.cpp,.c,.php,.rb,.go,.rs,.sql,.html,.css,.txt,.json,.xml,.yaml,.yml,.md,.sql"
            onChange={(e) => handleFileSelect(e.target.files)}
            className="hidden"
          />

          <textarea
            className={`min-h-20 max-h-52 w-full resize-y rounded-2xl border px-4 py-2.5 text-sm outline-none ring-0 placeholder:text-slate-400 transition ${
              dragActive
                ? "border-forest-500 bg-forest-50"
                : "border-forest-900/20 bg-white/90 focus:border-forest-500"
            }`}
            value={prompt}
            placeholder={hasPDFs ? "Ask about your uploaded documents..." : isImageRequest ? "Describe an image to generate..." : "Write your prompt..."}
            onChange={(e) => onPromptChange(e.target.value)}
          />

          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            disabled={uploadingFiles || loading}
            className="rounded-2xl border border-forest-900/20 bg-white px-3 py-2 text-sm font-semibold text-forest-700 transition hover:bg-forest-50 disabled:cursor-not-allowed disabled:opacity-60"
            title="Upload file"
          >
            Attach
          </button>
        </div>

        <button
          type="submit"
          disabled={!canSend || uploadingFiles}
          className="rounded-2xl bg-gradient-to-r from-forest-500 to-forest-700 px-6 py-2.5 font-semibold text-white transition hover:brightness-105 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {loading ? "Generating..." : uploadingFiles ? "Uploading..." : "Generate"}
        </button>
      </div>
    </form>
  );
}
