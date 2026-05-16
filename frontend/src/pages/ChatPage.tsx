import { useState } from "react";

import { Login } from "../components/auth/Login";
import { InputBar } from "../components/chat/InputBar";
import { MessageList } from "../components/chat/MessageList";
import { DataFrameAgentPanel } from "../components/dataframe/DataFrameAgentPanel";
import { SqlAssistantPanel } from "../components/sql/SqlAssistantPanel";
import ResearchPage from "./ResearchPage";
import ResearchMcpPage from "./ResearchMcpPage";
import TicTacToePage from "./TicTacToePage";
import { ThreadSidebar } from "../components/chat/ThreadSidebar";
import { useChat } from "../hooks/useChat";
import { signInWithPassword, signUpWithPassword } from "../lib/auth";

export function ChatPage() {
  const [mode, setMode] = useState<"chat" | "sql" | "dataframe" | "research" | "research_mcp" | "tictactoe">("chat");

  const {
    user,
    threads,
    activeThreadId,
    selectThread,
    createNewThread,
    renameThread,
    deleteThreadItem,
    messages,
    prompt,
    setPrompt,
    loading,
    error,
    modelName,
    canSend,
    send,
    generateImage,
    messagesRef,
    refreshSession,
    logout,
    attachments,
    setAttachments,
    handleFileUpload,
    setError,
  } = useChat();

  const handleLogin = async (email: string, password: string) => {
    const authError = await signInWithPassword(email, password);
    if (authError) {
      throw new Error(authError.message);
    }
    await refreshSession();
  };

  const handleSignup = async (fullName: string, email: string, password: string, confirmPassword: string) => {
    const authError = await signUpWithPassword(fullName, email, password, confirmPassword);
    if (authError) {
      throw new Error(authError.message);
    }
    await refreshSession();
  };

  if (!user) {
    return <Login onLogin={handleLogin} onSignup={handleSignup} error={error} />;
  }

  return (
    <main className="mx-auto w-full max-w-[1600px] px-4 py-4 sm:px-6">
      <section className="surface-card rounded-3xl fade-in-up">
        <div className="flex min-h-[calc(100vh-120px)]">
          <ThreadSidebar
            threads={threads}
            activeThreadId={activeThreadId}
            onSelectThread={(threadId) => void selectThread(threadId)}
            onCreateThread={() => void createNewThread()}
            onRenameThread={renameThread}
            onDeleteThread={deleteThreadItem}
          />

          <div className="flex min-w-0 flex-1 flex-col bg-[linear-gradient(145deg,rgba(255,255,255,0.7),rgba(239,248,244,0.82))]">
            <header className="flex flex-wrap items-start justify-between gap-4 border-b border-forest-900/10 p-5 sm:p-6">
              <div>
                <div className="mb-2 inline-flex items-center rounded-full border border-forest-200 bg-white/85 px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.14em] text-forest-700">
                  Live Operations Workspace
                </div>
                <h1 className="m-0 text-4xl font-bold tracking-tight text-forest-900">Mail Operations Dashboard</h1>
                <p className="mt-2 text-sm text-forest-800/80">{user.email}</p>
              </div>

              <div className="flex items-center gap-2 self-start rounded-full border border-forest-900/10 bg-white/80 p-1">
                <button
                  type="button"
                  className={`rounded-full px-3 py-2 text-xs font-semibold transition ${
                    mode === "chat" ? "bg-forest-700 text-white shadow" : "bg-transparent text-forest-800"
                  }`}
                  onClick={() => setMode("chat")}
                >
                  Chat
                </button>
                <button
                  type="button"
                  className={`rounded-full px-3 py-2 text-xs font-semibold transition ${
                    mode === "sql" ? "bg-forest-700 text-white shadow" : "bg-transparent text-forest-800"
                  }`}
                  onClick={() => setMode("sql")}
                >
                  SQL Assistant
                </button>
                <button
                  type="button"
                  className={`rounded-full px-3 py-2 text-xs font-semibold transition ${
                    mode === "dataframe" ? "bg-forest-700 text-white shadow" : "bg-transparent text-forest-800"
                  }`}
                  onClick={() => setMode("dataframe")}
                >
                  CSV/Sheets Agent
                </button>
                <button
                  type="button"
                  className={`rounded-full px-3 py-2 text-xs font-semibold transition ${
                    mode === "research" ? "bg-forest-700 text-white shadow" : "bg-transparent text-forest-800"
                  }`}
                  onClick={() => setMode("research")}
                >
                  Research Digest
                </button>
                <button
                  type="button"
                  className={`rounded-full px-3 py-2 text-xs font-semibold transition ${
                    mode === "research_mcp" ? "bg-forest-700 text-white shadow" : "bg-transparent text-forest-800"
                  }`}
                  onClick={() => setMode("research_mcp")}
                >
                  Research (MCP)
                </button>
                <button
                  type="button"
                  className={`rounded-full px-3 py-2 text-xs font-semibold transition ${
                    mode === "tictactoe" ? "bg-forest-700 text-white shadow" : "bg-transparent text-forest-800"
                  }`}
                  onClick={() => setMode("tictactoe")}
                >
                  🎮 Tic Tac Toe
                </button>
                <button
                  type="button"
                  className="rounded-full bg-slate-700 px-3 py-2 text-xs font-semibold text-white transition hover:bg-slate-800"
                  onClick={() => void logout()}
                >
                  Logout
                </button>
              </div>
            </header>

            {mode === "chat" ? (
              <>
                <MessageList messages={messages} messagesRef={messagesRef} />
                <InputBar
                  prompt={prompt}
                  loading={loading}
                  canSend={canSend}
                  attachments={attachments}
                  onPromptChange={setPrompt}
                  onSubmit={send}
                  onGenerateImage={generateImage}
                  onAttachmentsChange={setAttachments}
                  onFileUpload={handleFileUpload}
                  onUploadError={setError}
                />

                <footer className="space-y-2 border-t border-forest-900/10 bg-white/70 px-4 pb-4 pt-3 text-sm text-forest-800/80 sm:px-5 sm:pb-5">
                  <div className="inline-flex rounded-full border border-forest-900/15 bg-white px-3 py-1 text-xs font-semibold">
                    Model: {modelName || "n/a"}
                  </div>
                  {error && <div className="text-red-700">{error}</div>}
                </footer>
              </>
            ) : mode === "sql" ? (
              <SqlAssistantPanel />
            ) : mode === "dataframe" ? (
              <DataFrameAgentPanel />
            ) : mode === "research" ? (
              <ResearchPage />
            ) : mode === "research_mcp" ? (
              <ResearchMcpPage />
            ) : (
              <TicTacToePage />
            )}
          </div>
        </div>
      </section>
    </main>
  );
}
