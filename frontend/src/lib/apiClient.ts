import { AuthUser, ChatMessage, ChatThread, SendMessageResponse } from "../types/chat";

const API_BASE = import.meta.env.VITE_API_BASE || "http://127.0.0.1:8000";

function authHeaders(token: string): HeadersInit {
  return {
    "Content-Type": "application/json",
    Authorization: `Bearer ${token}`,
  };
}

async function parseOrThrow<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const payload = await response.json().catch(() => ({}));
    throw new Error(payload.detail || `HTTP ${response.status}`);
  }
  return (await response.json()) as T;
}

export async function getCurrentUser(token: string): Promise<AuthUser> {
  const response = await fetch(`${API_BASE}/api/auth/me`, {
    method: "GET",
    headers: authHeaders(token),
  });
  return parseOrThrow<AuthUser>(response);
}

export async function getThreads(token: string): Promise<ChatThread[]> {
  const response = await fetch(`${API_BASE}/api/threads`, {
    method: "GET",
    headers: authHeaders(token),
  });
  return parseOrThrow<ChatThread[]>(response);
}

export async function createThread(token: string, title?: string): Promise<ChatThread> {
  const response = await fetch(`${API_BASE}/api/threads`, {
    method: "POST",
    headers: authHeaders(token),
    body: JSON.stringify({ title: title ?? null }),
  });
  return parseOrThrow<ChatThread>(response);
}

export async function getThreadMessages(token: string, threadId: string): Promise<ChatMessage[]> {
  const response = await fetch(`${API_BASE}/api/threads/${threadId}/messages`, {
    method: "GET",
    headers: authHeaders(token),
  });
  return parseOrThrow<ChatMessage[]>(response);
}

export async function sendThreadMessage(token: string, threadId: string, message: string): Promise<SendMessageResponse> {
  const response = await fetch(`${API_BASE}/api/threads/${threadId}/messages`, {
    method: "POST",
    headers: authHeaders(token),
    body: JSON.stringify({ message }),
  });
  return parseOrThrow<SendMessageResponse>(response);
}

export async function updateThread(token: string, threadId: string, title: string): Promise<ChatThread> {
  const response = await fetch(`${API_BASE}/api/threads/${threadId}`, {
    method: "PUT",
    headers: authHeaders(token),
    body: JSON.stringify({ title }),
  });
  return parseOrThrow<ChatThread>(response);
}

export async function deleteThread(token: string, threadId: string): Promise<{ success: boolean; message: string }> {
  const response = await fetch(`${API_BASE}/api/threads/${threadId}`, {
    method: "DELETE",
    headers: authHeaders(token),
  });
  return parseOrThrow<{ success: boolean; message: string }>(response);
}
