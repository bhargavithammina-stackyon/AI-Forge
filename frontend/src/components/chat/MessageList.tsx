import { RefObject } from "react";

import { cn } from "../../lib/utils";
import { ChatMessage } from "../../types/chat";

type MessageListProps = {
  messages: ChatMessage[];
  messagesRef: RefObject<HTMLDivElement>;
};

export function MessageList({ messages, messagesRef }: MessageListProps) {
  return (
    <div ref={messagesRef} className="flex h-[55vh] flex-col gap-3 overflow-y-auto p-5 sm:h-[58vh] sm:p-6">
      {messages.map((msg) => (
        <div
          key={msg.id}
          className={cn(
            "max-w-[85%] rounded-xl px-4 py-3 text-sm leading-relaxed shadow-sm sm:max-w-[80%]",
            msg.role === "user" ? "self-end bg-forest-100 text-forest-900" : "self-start bg-sky-50 text-slate-800"
          )}
        >
          {msg.content}
        </div>
      ))}
    </div>
  );
}
