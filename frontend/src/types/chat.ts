export type Role = "user" | "assistant";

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
