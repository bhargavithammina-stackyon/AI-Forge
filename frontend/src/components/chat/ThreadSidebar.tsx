import { FormEvent, useState } from "react";
import { ChatThread } from "../../types/chat";
import { cn } from "../../lib/utils";

type ThreadSidebarProps = {
  threads: ChatThread[];
  activeThreadId: string;
  onSelectThread: (threadId: string) => void;
  onCreateThread: () => void;
  onRenameThread?: (threadId: string, newTitle: string) => Promise<string | null>;
  onDeleteThread?: (threadId: string) => Promise<string | null>;
};

export function ThreadSidebar({
  threads,
  activeThreadId,
  onSelectThread,
  onCreateThread,
  onRenameThread,
  onDeleteThread,
}: ThreadSidebarProps) {
  const [editingThreadId, setEditingThreadId] = useState<string | null>(null);
  const [editingTitle, setEditingTitle] = useState("");
  const [hoveredThreadId, setHoveredThreadId] = useState<string | null>(null);

  const handleStartEdit = (thread: ChatThread, e: React.MouseEvent) => {
    e.stopPropagation();
    setEditingThreadId(thread.id);
    setEditingTitle(thread.title || "");
  };

  const handleSaveEdit = async (threadId: string, e: FormEvent) => {
    e.preventDefault();
    if (!onRenameThread || !editingTitle.trim()) return;

    const error = await onRenameThread(threadId, editingTitle);
    if (!error) {
      setEditingThreadId(null);
    }
  };

  const handleDelete = async (threadId: string, e: React.MouseEvent) => {
    e.stopPropagation();
    if (!onDeleteThread) return;

    if (confirm("Are you sure you want to delete this thread? This cannot be undone.")) {
      await onDeleteThread(threadId);
    }
  };

  return (
    <aside className="hidden w-72 flex-col border-r border-forest-900/10 bg-[linear-gradient(180deg,rgba(255,255,255,0.72),rgba(240,249,245,0.86))] p-4 lg:flex">
      <div className="mb-3 rounded-2xl border border-forest-200/80 bg-white/75 p-3">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-semibold uppercase tracking-[0.1em] text-forest-900">Threads</h2>
          <button
            className="rounded-full bg-forest-600 px-3 py-1.5 text-xs font-semibold text-white transition hover:brightness-105"
            onClick={onCreateThread}
            type="button"
          >
            New
          </button>
        </div>
        <p className="mt-2 text-xs text-forest-700/80">Pin your key conversations for demos and stakeholder walkthroughs.</p>
      </div>

      <div className="flex flex-1 flex-col gap-2 overflow-y-auto pr-1">
        {threads.length === 0 && (
          <div className="rounded-xl border border-dashed border-forest-300 bg-white/70 px-3 py-6 text-center text-xs text-forest-700">
            No threads yet. Create your first workspace conversation.
          </div>
        )}

        {threads.map((thread) => (
          <div
            key={thread.id}
            className={cn(
              "group flex items-center gap-2 rounded-xl border px-3 py-2.5 transition",
              activeThreadId === thread.id
                ? "border-forest-500/40 bg-forest-100/85 shadow-sm"
                : "border-transparent bg-white/80 hover:border-forest-300 hover:bg-white"
            )}
            onMouseEnter={() => setHoveredThreadId(thread.id)}
            onMouseLeave={() => setHoveredThreadId(null)}
          >
            {editingThreadId === thread.id ? (
              <form onSubmit={(e) => handleSaveEdit(thread.id, e)} className="flex w-full gap-2">
                <input
                  type="text"
                  value={editingTitle}
                  onChange={(e) => setEditingTitle(e.target.value)}
                  autoFocus
                  className="flex-1 rounded-md border border-forest-500 px-2 py-1 text-xs focus:outline-none"
                  onBlur={(e) => {
                    if (e.currentTarget.value.trim()) {
                      handleSaveEdit(thread.id, e as unknown as FormEvent);
                    } else {
                      setEditingThreadId(null);
                    }
                  }}
                />
              </form>
            ) : (
              <>
                <button
                  type="button"
                  onClick={() => onSelectThread(thread.id)}
                  className="flex-1 truncate text-left text-sm font-medium text-forest-800"
                >
                  {thread.title || "Untitled"}
                </button>
                {(hoveredThreadId === thread.id || onRenameThread || onDeleteThread) && (
                  <div className="flex gap-1 opacity-0 transition group-hover:opacity-100">
                    {onRenameThread && (
                      <button
                        type="button"
                        onClick={(e) => handleStartEdit(thread, e)}
                        className="rounded px-2 py-1 text-xs text-forest-600 hover:bg-forest-200"
                        title="Rename"
                      >
                        ✎
                      </button>
                    )}
                    {onDeleteThread && (
                      <button
                        type="button"
                        onClick={(e) => handleDelete(thread.id, e)}
                        className="rounded px-2 py-1 text-xs text-red-600 hover:bg-red-100"
                        title="Delete"
                      >
                        ✕
                      </button>
                    )}
                  </div>
                )}
              </>
            )}
          </div>
        ))}
      </div>
    </aside>
  );
}
