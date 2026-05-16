export type SQLConnection = {
  id: string;
  name: string;
  host: string;
  port: number;
  username: string;
  database_name: string;
  ssl_mode: string;
  created_at: string;
  updated_at: string;
};

export type SQLConnectionCreateRequest = {
  name: string;
  host: string;
  port: number;
  username: string;
  password: string;
  database_name: string;
  ssl_mode?: "disable" | "allow" | "prefer" | "require" | "verify-ca" | "verify-full";
};

export type SQLAskRequest = {
  connection_id: string;
  question: string;
  max_rows?: number;
};

export type SQLQueryResult = {
  columns: string[];
  rows: Record<string, unknown>[];
  row_count: number;
};

export type SQLAskResponse = {
  model: string;
  question: string;
  generated_sql: string;
  answer: string;
  result: SQLQueryResult;
  intermediate_steps: Record<string, unknown>[];
};
