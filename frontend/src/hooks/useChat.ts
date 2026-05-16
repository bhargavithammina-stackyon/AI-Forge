import { FormEvent, useEffect, useMemo, useRef, useState } from "react";

import { createThread, deleteThread, getThreadMessages, getThreads, sendThreadMessage, sendThreadMessageStream, updateThread, uploadFile } from "../lib/apiClient";
import { getAccessToken, signOut, getCurrentUser as getCurrentUserFromStorage } from "../lib/auth";
import { Attachment, AuthUser, ChatMessage, ChatThread } from "../types/chat";

export function useChat() {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [accessToken, setAccessToken] = useState("");
  const [threads, setThreads] = useState<ChatThread[]>([]);
  const [activeThreadId, setActiveThreadId] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [prompt, setPrompt] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [modelName, setModelName] = useState("");
  const [attachments, setAttachments] = useState<Attachment[]>([]);
  const messagesRef = useRef<HTMLDivElement | null>(null);
  const messagesCacheRef = useRef<Record<string, ChatMessage[]>>({});
  const selectedThreadIdRef = useRef("");

  const canSend = useMemo(() => !loading && !!activeThreadId && prompt.trim().length > 0, [loading, activeThreadId, prompt]);

  const scrollToBottom = () => {
    const el = messagesRef.current;
    if (el) {
      requestAnimationFrame(() => {
        el.scrollTop = el.scrollHeight;
      });
    }
  };

  const initialize = async () => {
    setError("");
    const token = getAccessToken();
    if (!token) {
      setUser(null);
      setAccessToken("");
      setThreads([]);
      setMessages([]);
      setActiveThreadId("");
      setAttachments([]);
      messagesCacheRef.current = {};
      return;
    }

    setAccessToken(token);
    
    // Get user from storage (no need to call backend just for this)
    const userFromStorage = await getCurrentUserFromStorage();
    if (userFromStorage) {
      setUser(userFromStorage as AuthUser);
    }

    const existingThreads = await getThreads(token);
    setThreads(existingThreads);

    let initialThreadId = existingThreads[0]?.id;
    if (!initialThreadId) {
      const created = await createThread(token, "New Chat");
      initialThreadId = created.id;
      setThreads([created]);
    }

    setActiveThreadId(initialThreadId);
    selectedThreadIdRef.current = initialThreadId;
    const threadMessages = await getThreadMessages(token, initialThreadId);
    messagesCacheRef.current[initialThreadId] = threadMessages;
    setMessages(threadMessages);
    scrollToBottom();
  };

  useEffect(() => {
    initialize().catch((err) => {
      const errMessage = err instanceof Error ? err.message : "Unknown error";
      setError(`Failed to initialize chat: ${errMessage}`);
    });
  }, []);

  const selectThread = async (threadId: string) => {
    if (!accessToken) return;
    setActiveThreadId(threadId);
    selectedThreadIdRef.current = threadId;
    setError("");
    setAttachments([]); // Clear attachments when switching threads

    const cached = messagesCacheRef.current[threadId];
    if (cached) {
      setMessages(cached);
      scrollToBottom();
    }

    const threadMessages = await getThreadMessages(accessToken, threadId);
    messagesCacheRef.current[threadId] = threadMessages;
    if (selectedThreadIdRef.current === threadId) {
      setMessages(threadMessages);
    }
    scrollToBottom();
  };

  const createNewThread = async () => {
    if (!accessToken) return;
    const created = await createThread(accessToken, "New Chat");
    messagesCacheRef.current[created.id] = [];
    setThreads((prev) => [created, ...prev]);
    await selectThread(created.id);
  };

  const handleFileUpload = async (file: File): Promise<Attachment | null> => {
    if (!accessToken) {
      throw new Error("No access token");
    }
    try {
      const uploadResponse = await uploadFile(accessToken, file);
      return {
        file_id: uploadResponse.file_id,
        file_name: uploadResponse.file_name,
        file_type: uploadResponse.file_type,
        file_url: uploadResponse.file_url,
        file_size: uploadResponse.file_size,
      };
    } catch (err) {
      const errMessage = err instanceof Error ? err.message : "Failed to upload file";
      throw new Error(errMessage);
    }
  };

  const sendMessagePayload = async (message: string, outgoingAttachments: Attachment[], useStreaming: boolean = true) => {
    if (!message || loading || !accessToken || !activeThreadId) return;

    setPrompt("");
    setAttachments([]);
    setError("");
    setLoading(true);

    const now = new Date().toISOString();
    const tempUserId = `temp-user-${Date.now()}`;
    const tempAssistantId = `temp-assistant-${Date.now()}`;
    const tempUserMessage: ChatMessage = {
      id: tempUserId,
      thread_id: activeThreadId,
      role: "user",
      content: message,
      created_at: now,
      attachments: outgoingAttachments,
    };
    const tempAssistantMessage: ChatMessage = {
      id: tempAssistantId,
      thread_id: activeThreadId,
      role: "assistant",
      content: "",
      created_at: now,
      attachments: [],
      citations: [],
    };

    setMessages((prev) => {
      const updated = [...prev, tempUserMessage, tempAssistantMessage];
      messagesCacheRef.current[activeThreadId] = updated;
      return updated;
    });
    scrollToBottom();

    try {
      const payload = useStreaming
        ? await sendThreadMessageStream(
            accessToken,
            activeThreadId,
            message,
            outgoingAttachments,
            (delta) => {
              setMessages((prev) => {
                const updated = prev.map((item) =>
                  item.id === tempAssistantId ? { ...item, content: (item.content || "") + delta } : item
                );
                messagesCacheRef.current[activeThreadId] = updated;
                return updated;
              });
            }
          )
        : await sendThreadMessage(accessToken, activeThreadId, message, outgoingAttachments);

      setModelName(payload.model);
      setMessages((prev) => {
        const updatedMessages = prev.map((item) => {
          if (item.id === tempUserId) {
            return payload.user_message;
          }
          if (item.id === tempAssistantId) {
            return payload.assistant_message;
          }
          return item;
        });
        messagesCacheRef.current[payload.thread_id] = updatedMessages;
        return updatedMessages;
      });
      setThreads((prev) => {
        const updated = prev.map((item) =>
          item.id === payload.thread_id ? { ...item, updated_at: new Date().toISOString() } : item
        );
        return updated.sort((a, b) => b.updated_at.localeCompare(a.updated_at));
      });
    } catch (err) {
      const errMessage = err instanceof Error ? err.message : "Unknown error";
      setError(`Request failed: ${errMessage}`);
      setMessages((prev) => {
        const updated = prev.filter((item) => item.id !== tempAssistantId);
        messagesCacheRef.current[activeThreadId] = updated;
        return updated;
      });
    } finally {
      setLoading(false);
      scrollToBottom();
    }
  };

  const send = async (event?: FormEvent) => {
    event?.preventDefault();
    const message = prompt.trim();
    await sendMessagePayload(message, attachments);
  };

  const generateImage = async (event?: FormEvent) => {
    event?.preventDefault();
    const imagePrompt = prompt.trim();
    if (!imagePrompt) return;
    await sendMessagePayload(`/image ${imagePrompt}`, [], false);
  };

  const logout = async () => {
    await signOut();
    messagesCacheRef.current = {};
    await initialize();
  };

  const refreshSession = async () => {
    await initialize();
  };

  const renameThread = async (threadId: string, newTitle: string): Promise<string | null> => {
    if (!accessToken) return "No access token";
    try {
      const updatedThread = await updateThread(accessToken, threadId, newTitle);
      setThreads((prev) =>
        prev.map((thread) =>
          thread.id === threadId ? { ...thread, title: updatedThread.title, updated_at: updatedThread.updated_at } : thread
        )
      );
      return null;
    } catch (err) {
      const errMessage = err instanceof Error ? err.message : "Failed to rename thread";
      return errMessage;
    }
  };

  const deleteThreadItem = async (threadId: string): Promise<string | null> => {
    if (!accessToken) return "No access token";
    try {
      await deleteThread(accessToken, threadId);
      setThreads((prev) => prev.filter((thread) => thread.id !== threadId));
      
      // If deleted thread was active, select another one
      if (activeThreadId === threadId) {
        if (threads.length > 1) {
          const nextThread = threads.find((t) => t.id !== threadId);
          if (nextThread) {
            await selectThread(nextThread.id);
          }
        } else {
          // Create a new thread if none exists
          await createNewThread();
        }
      }
      return null;
    } catch (err) {
      const errMessage = err instanceof Error ? err.message : "Failed to delete thread";
      return errMessage;
    }
  };

  return {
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
    logout,
    refreshSession,
    attachments,
    setAttachments,
    handleFileUpload,
    setError,
  };
}
