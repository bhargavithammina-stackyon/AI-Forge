import { RefObject } from "react";

import { AttachmentRenderer } from "./AttachmentRenderer";
import { cn } from "../../lib/utils";
import { ChatMessage } from "../../types/chat";

type MessageListProps = {
  messages: ChatMessage[];
  messagesRef: RefObject<HTMLDivElement>;
};

export function MessageList({ messages, messagesRef }: MessageListProps) {
  return (
    <div ref={messagesRef} className="flex h-[55vh] flex-col gap-4 overflow-y-auto p-5 sm:h-[58vh] sm:p-6">
      {messages.length === 0 && (
        <div className="mx-auto mt-8 max-w-xl rounded-2xl border border-dashed border-forest-300 bg-white/70 px-6 py-8 text-center text-sm text-forest-800">
          Start with a clear business prompt, upload supporting files, and shape a presentation-ready answer.
        </div>
      )}

      {messages.map((msg) => (
        <div
          key={msg.id}
          className={cn(
            "flex max-w-[86%] flex-col rounded-2xl border px-4 py-3 text-sm leading-relaxed shadow-sm sm:max-w-[80%]",
            msg.role === "user"
              ? "self-end border-forest-300/60 bg-forest-100/90 text-forest-900"
              : "self-start border-sky-200 bg-sky-50/85 text-slate-800"
          )}
        >
          <div>{msg.content}</div>

          {msg.attachments && msg.attachments.length > 0 && (
            <div className="mt-3 space-y-2">
              {msg.attachments.map((attachment) => (
                <AttachmentRenderer key={attachment.file_id} attachment={attachment} />
              ))}
            </div>
          )}

          {msg.role === "assistant" && msg.citations && msg.citations.length > 0 && (
            <div className="mt-3 rounded-lg border border-sky-200 bg-sky-100/60 p-3 text-xs text-slate-700">
              <div className="mb-2 font-semibold text-slate-800">Sources used</div>
              <div className="space-y-2">
                {msg.citations.map((citation) => (
                  <div key={citation.source_id} className="rounded border border-sky-200 bg-white p-2">
                    <div className="mb-1 text-[11px] font-medium text-slate-600">
                      {citation.file_name || "Document"}
                      {typeof citation.page_number === "number" ? ` - page ${citation.page_number}` : ""}
                      {typeof citation.chunk_index === "number" ? ` - chunk ${citation.chunk_index}` : ""}
                      {typeof citation.score === "number" ? ` - score ${citation.score.toFixed(3)}` : ""}
                    </div>
                    <mark className="rounded bg-yellow-100 px-1 py-0.5 text-[11px] leading-relaxed text-slate-700">
                      {citation.text.slice(0, 220)}
                      {citation.text.length > 220 ? "..." : ""}
                    </mark>
                  </div>
                ))}
              </div>
            </div>
          )}

          <div className="mt-2 text-[11px] uppercase tracking-wide text-forest-700/65">
            {msg.role === "user" ? "Presenter" : "Assistant"}
          </div>
        </div>
      ))}
    </div>
  );
}
