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
    <aside className="hidden w-64 flex-col border-r border-forest-900/10 bg-white/70 p-4 lg:flex">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold text-forest-900">Threads</h2>
        <button
          className="rounded bg-forest-600 px-2 py-1 text-xs font-semibold text-white"
          onClick={onCreateThread}
          type="button"
        >
          New
        </button>
      </div>
      <div className="mt-3 flex flex-1 flex-col gap-2 overflow-y-auto">
        {threads.map((thread) => (
          <div
            key={thread.id}
            className={cn(
              "group flex items-center rounded px-3 py-2",
              activeThreadId === thread.id ? "bg-forest-100" : "bg-white hover:bg-forest-50"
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
                  className="flex-1 rounded border border-forest-600 px-2 py-1 text-xs focus:outline-none"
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
                  className="flex-1 truncate text-left text-sm text-forest-800"
                >
                  {thread.title || "Untitled"}
                </button>
                {(hoveredThreadId === thread.id || onRenameThread || onDeleteThread) && (
                  <div className="flex gap-1 opacity-0 group-hover:opacity-100">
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
