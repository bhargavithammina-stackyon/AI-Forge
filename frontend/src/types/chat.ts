export type Role = "user" | "assistant";

export type AttachmentFileType = "image" | "video" | "code" | "table" | "formula" | "pdf";

export type Attachment = {
  file_id: string;
  file_name: string;
  file_type: AttachmentFileType;
  file_url: string;
  file_size: number;
};

export type ChatThread = {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
};

export type ChatMessage = {
  id: string;
  thread_id: string;
  role: Role;
  content: string;
  created_at: string;
  attachments?: Attachment[];
  citations?: Citation[];
};

export type Citation = {
  source_id: string;
  file_id?: string | null;
  file_name?: string | null;
  chunk_index?: number | null;
  page_number?: number | null;
  score?: number | null;
  text: string;
};

export type SendMessageResponse = {
  thread_id: string;
  model: string;
  user_message: ChatMessage;
  assistant_message: ChatMessage;
};

export type AuthUser = {
  id: string;
  email: string;
};

export type FileUploadResponse = {
  file_id: string;
  file_name: string;
  file_type: AttachmentFileType;
  file_url: string;
  file_size: number;
  upload_time: string;
};
