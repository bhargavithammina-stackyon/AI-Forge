import { Login } from "../components/auth/Login";
import { InputBar } from "../components/chat/InputBar";
import { MessageList } from "../components/chat/MessageList";
import { ThreadSidebar } from "../components/chat/ThreadSidebar";
import { useChat } from "../hooks/useChat";
import { signInWithPassword, signUpWithPassword } from "../lib/auth";

export function ChatPage() {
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
    messagesRef,
    refreshSession,
    logout,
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
    <main className="mx-auto max-w-6xl p-4 sm:p-6">
      <section className="overflow-hidden rounded-2xl border border-forest-900/10 bg-white/80 shadow-[0_25px_50px_-12px_rgba(0,0,0,0.15)] backdrop-blur">
        <div className="flex min-h-[72vh]">
          <ThreadSidebar
            threads={threads}
            activeThreadId={activeThreadId}
            onSelectThread={(threadId) => void selectThread(threadId)}
            onCreateThread={() => void createNewThread()}
            onRenameThread={renameThread}
            onDeleteThread={deleteThreadItem}
          />
          <div className="flex min-w-0 flex-1 flex-col">
            <header className="flex items-center justify-between border-b border-forest-900/10 p-5 sm:p-6">
              <div>
                <h1 className="m-0 text-2xl font-bold tracking-tight text-forest-900">Mail Operations Dashboard</h1>
                <p className="mt-2 text-sm text-forest-800/80">{user.email}</p>
              </div>
              <button
                type="button"
                className="rounded bg-slate-700 px-3 py-2 text-xs font-semibold text-white"
                onClick={() => void logout()}
              >
                Logout
              </button>
            </header>

            <MessageList messages={messages} messagesRef={messagesRef} />
            <InputBar
              prompt={prompt}
              loading={loading}
              canSend={canSend}
              onPromptChange={setPrompt}
              onSubmit={send}
            />

            <footer className="space-y-1 px-4 pb-4 text-sm text-forest-800/80 sm:px-5 sm:pb-5">
              <div>Model: {modelName || "n/a"}</div>
              {error && <div className="text-red-700">{error}</div>}
            </footer>
          </div>
        </div>
      </section>
    </main>
  );
}
