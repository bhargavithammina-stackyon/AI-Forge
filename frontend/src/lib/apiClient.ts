import { Attachment, AuthUser, ChatMessage, ChatThread, FileUploadResponse, SendMessageResponse } from "../types/chat";
import {
  DataFrameFileQueryResponse,
  DataFrameSheetQueryRequest,
  DataFrameSheetQueryResponse,
} from "../types/dataframeAgent";
import { SQLAskRequest, SQLAskResponse, SQLConnection, SQLConnectionCreateRequest } from "../types/sqlAssistant";
import { ResearchDigest, ResearchDigestProgress, ResearchDigestRequest } from "../types/research";

const API_BASE_KEY = "stackyon_api_base";
export const API_BASE = {
  toString(): string {
    return (
      import.meta.env.VITE_API_BASE ||
      localStorage.getItem(API_BASE_KEY) ||
      "http://127.0.0.1:8001"
    );
  },
};

function authHeaders(token: string, includeContentType: boolean = true): HeadersInit {
  const headers: HeadersInit = {
    Authorization: `Bearer ${token}`,
  };
  if (includeContentType) {
    headers["Content-Type"] = "application/json";
  }
  return headers;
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

export async function sendThreadMessage(
  token: string,
  threadId: string,
  message: string,
  attachments?: Attachment[],
  ragFilters?: Record<string, string | number | boolean>
): Promise<SendMessageResponse> {
  const response = await fetch(`${API_BASE}/api/threads/${threadId}/messages`, {
    method: "POST",
    headers: authHeaders(token),
    body: JSON.stringify({ message, attachments: attachments || [], rag_filters: ragFilters || null }),
  });
  return parseOrThrow<SendMessageResponse>(response);
}

export async function sendThreadMessageStream(
  token: string,
  threadId: string,
  message: string,
  attachments: Attachment[] | undefined,
  onDelta: (delta: string) => void,
  ragFilters?: Record<string, string | number | boolean>
): Promise<SendMessageResponse> {
  const response = await fetch(`${API_BASE}/api/threads/${threadId}/messages/stream`, {
    method: "POST",
    headers: authHeaders(token),
    body: JSON.stringify({ message, attachments: attachments || [], rag_filters: ragFilters || null }),
  });

  if (!response.ok || !response.body) {
    return parseOrThrow<SendMessageResponse>(response);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buffer = "";
  let finalPayload: SendMessageResponse | null = null;

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const frames = buffer.split("\n\n");
    buffer = frames.pop() || "";

    for (const frame of frames) {
      const lines = frame.split("\n");
      const eventLine = lines.find((line) => line.startsWith("event:"));
      const dataLine = lines.find((line) => line.startsWith("data:"));
      if (!eventLine || !dataLine) continue;

      const eventType = eventLine.replace("event:", "").trim();
      const data = JSON.parse(dataLine.replace("data:", "").trim());

      if (eventType === "chunk" && typeof data.delta === "string") {
        onDelta(data.delta);
      } else if (eventType === "done") {
        finalPayload = data as SendMessageResponse;
      } else if (eventType === "error") {
        throw new Error(data.detail || "Streaming failed");
      }
    }
  }

  if (!finalPayload) {
    throw new Error("Stream completed without final payload");
  }

  return finalPayload;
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

export async function uploadFile(token: string, file: File): Promise<FileUploadResponse> {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${API_BASE}/api/files/upload`, {
    method: "POST",
    headers: authHeaders(token, false), // Don't set Content-Type for multipart/form-data
    body: formData,
  });
  return parseOrThrow<FileUploadResponse>(response);
}

export async function listSqlConnections(token: string): Promise<SQLConnection[]> {
  const response = await fetch(`${API_BASE}/api/sql/connections`, {
    method: "GET",
    headers: authHeaders(token),
  });
  return parseOrThrow<SQLConnection[]>(response);
}

export async function createSqlConnection(token: string, payload: SQLConnectionCreateRequest): Promise<SQLConnection> {
  const response = await fetch(`${API_BASE}/api/sql/connections`, {
    method: "POST",
    headers: authHeaders(token),
    body: JSON.stringify(payload),
  });
  return parseOrThrow<SQLConnection>(response);
}

export async function deleteSqlConnection(token: string, connectionId: string): Promise<{ success: boolean }> {
  const response = await fetch(`${API_BASE}/api/sql/connections/${connectionId}`, {
    method: "DELETE",
    headers: authHeaders(token),
  });
  return parseOrThrow<{ success: boolean }>(response);
}

export async function askSqlQuestion(token: string, payload: SQLAskRequest): Promise<SQLAskResponse> {
  const response = await fetch(`${API_BASE}/api/sql/query`, {
    method: "POST",
    headers: authHeaders(token),
    body: JSON.stringify(payload),
  });
  return parseOrThrow<SQLAskResponse>(response);
}

export async function askSqlQuestionStream(
  token: string,
  payload: SQLAskRequest,
  onDelta: (delta: string) => void,
): Promise<SQLAskResponse> {
  const response = await fetch(`${API_BASE}/api/sql/query/stream`, {
    method: "POST",
    headers: authHeaders(token),
    body: JSON.stringify(payload),
  });

  if (!response.ok || !response.body) {
    return parseOrThrow<SQLAskResponse>(response);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buffer = "";
  let finalPayload: SQLAskResponse | null = null;

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const frames = buffer.split("\n\n");
    buffer = frames.pop() || "";

    for (const frame of frames) {
      const lines = frame.split("\n");
      const eventLine = lines.find((line) => line.startsWith("event:"));
      const dataLine = lines.find((line) => line.startsWith("data:"));
      if (!eventLine || !dataLine) continue;

      const eventType = eventLine.replace("event:", "").trim();
      const data = JSON.parse(dataLine.replace("data:", "").trim());

      if (eventType === "chunk" && typeof data.delta === "string") {
        onDelta(data.delta);
      } else if (eventType === "done") {
        finalPayload = data as SQLAskResponse;
      } else if (eventType === "error") {
        throw new Error(data.detail || "SQL streaming failed");
      }
    }
  }

  if (!finalPayload) {
    throw new Error("SQL stream completed without final payload");
  }

  return finalPayload;
}

export async function getDataFrameConfig(
  token: string,
): Promise<{ service_account_email: string | null }> {
  const response = await fetch(`${API_BASE}/api/dataframe/config`, {
    method: "GET",
    headers: authHeaders(token),
  });
  return parseOrThrow<{ service_account_email: string | null }>(response);
}

export async function queryDataFrameFromFile(
  token: string,
  payload: {
    question: string;
    file: File;
    maxPreviewRows?: number;
  },
): Promise<DataFrameFileQueryResponse> {
  const formData = new FormData();
  formData.append("question", payload.question);
  formData.append("file", payload.file);
  formData.append("max_preview_rows", String(payload.maxPreviewRows ?? 20));

  const response = await fetch(`${API_BASE}/api/dataframe/query/file`, {
    method: "POST",
    headers: authHeaders(token, false),
    body: formData,
  });
  return parseOrThrow<DataFrameFileQueryResponse>(response);
}

export async function queryDataFrameFromGoogleSheet(
  token: string,
  payload: DataFrameSheetQueryRequest,
): Promise<DataFrameSheetQueryResponse> {
  const response = await fetch(`${API_BASE}/api/dataframe/query/sheet`, {
    method: "POST",
    headers: authHeaders(token),
    body: JSON.stringify(payload),
  });
  return parseOrThrow<DataFrameSheetQueryResponse>(response);
}

export async function generateResearchDigest(
  token: string,
  payload: ResearchDigestRequest,
): Promise<ResearchDigest> {
  const response = await fetch(`${API_BASE}/api/research/digest`, {
    method: "POST",
    headers: authHeaders(token),
    body: JSON.stringify(payload),
  });
  return parseOrThrow<ResearchDigest>(response);
}

export async function generateResearchDigestStream(
  token: string,
  payload: ResearchDigestRequest,
  onProgress: (progress: ResearchDigestProgress) => void,
  signal?: AbortSignal,
): Promise<ResearchDigest> {
  const response = await fetch(`${API_BASE}/api/research/digest/stream`, {
    method: "POST",
    headers: authHeaders(token),
    body: JSON.stringify(payload),
    signal,
  });

  if (!response.ok || !response.body) {
    return parseOrThrow<ResearchDigest>(response);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buffer = "";
  let finalDigest: ResearchDigest | null = null;

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const lines = buffer.split("\n");
    buffer = lines.pop() || "";

    for (const line of lines) {
      if (line.trim()) {
        try {
          const progress = JSON.parse(line) as ResearchDigestProgress;
          onProgress(progress);
          if (progress.digest) {
            finalDigest = progress.digest;
          }
        } catch (e) {
          console.warn("Failed to parse progress line:", line, e);
        }
      }
    }
  }

  if (!finalDigest) {
    throw new Error("Stream completed without final digest");
  }

  return finalDigest;
}

export async function generateResearchDigestMcp(
  token: string,
  payload: ResearchDigestRequest,
): Promise<ResearchDigest> {
  const response = await fetch(`${API_BASE}/api/research-mcp/run`, {
    method: "POST",
    headers: authHeaders(token),
    body: JSON.stringify(payload),
  });
  return parseOrThrow<ResearchDigest>(response);
}

export async function generateResearchDigestMcpStream(
  token: string,
  payload: ResearchDigestRequest,
  onProgress: (progress: ResearchDigestProgress) => void,
  signal?: AbortSignal,
): Promise<ResearchDigest> {
  const response = await fetch(`${API_BASE}/api/research-mcp/stream`, {
    method: "POST",
    headers: authHeaders(token),
    body: JSON.stringify(payload),
    signal,
  });

  if (!response.ok || !response.body) {
    return parseOrThrow<ResearchDigest>(response);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buffer = "";
  let finalDigest: ResearchDigest | null = null;

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const lines = buffer.split("\n");
    buffer = lines.pop() || "";

    for (const line of lines) {
      if (line.trim()) {
        try {
          const progress = JSON.parse(line) as ResearchDigestProgress;
          onProgress(progress);
          if (progress.digest) {
            finalDigest = progress.digest;
          }
        } catch (e) {
          console.warn("Failed to parse MCP progress line:", line, e);
        }
      }
    }
  }

  if (!finalDigest) {
    throw new Error("MCP stream completed without final digest");
  }

  return finalDigest;
}

export async function getResearchDigestMcpHistory(
  token: string,
  limit: number = 20,
): Promise<{ items: Array<Record<string, unknown>> }> {
  const response = await fetch(`${API_BASE}/api/research-mcp/history?limit=${limit}`, {
    method: "GET",
    headers: authHeaders(token),
  });
  return parseOrThrow<{ items: Array<Record<string, unknown>> }>(response);
}
