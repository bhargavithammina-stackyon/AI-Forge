import { FormEvent } from "react";

type InputBarProps = {
  prompt: string;
  loading: boolean;
  canSend: boolean;
  onPromptChange: (value: string) => void;
  onSubmit: (event?: FormEvent) => Promise<void>;
};

export function InputBar({ prompt, loading, canSend, onPromptChange, onSubmit }: InputBarProps) {
  return (
    <form onSubmit={onSubmit} className="grid gap-3 border-t border-forest-900/10 p-4 sm:grid-cols-[1fr_auto] sm:p-5">
      <textarea
        className="min-h-20 max-h-52 w-full resize-y rounded-xl border border-forest-900/20 bg-white px-3 py-2 text-sm outline-none ring-0 placeholder:text-slate-400 focus:border-forest-500"
        value={prompt}
        placeholder="Ask anything..."
        onChange={(e) => onPromptChange(e.target.value)}
      />
      <button
        type="submit"
        disabled={!canSend}
        className="rounded-xl bg-gradient-to-b from-forest-500 to-forest-700 px-5 py-2 font-semibold text-white transition hover:brightness-105 disabled:cursor-not-allowed disabled:opacity-60"
      >
        {loading ? "Thinking..." : "Send"}
      </button>
    </form>
  );
}
