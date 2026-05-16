export type DataFrameIntermediateStep = {
  tool?: string | null;
  tool_input?: unknown;
  log?: string | null;
  observation?: string;
  value?: string;
};

export type DataFrameQueryResponse = {
  model: string;
  source_type: "file" | "google_sheet" | string;
  source_name: string;
  question: string;
  answer: string;
  dataframe_rows: number;
  dataframe_columns: number;
  columns: string[];
  preview_rows: Record<string, unknown>[];
  intermediate_steps: DataFrameIntermediateStep[];
  generated_python_steps: string[];
};

export type DataFrameFileQueryResponse = DataFrameQueryResponse;
export type DataFrameSheetQueryResponse = DataFrameQueryResponse;

export type DataFrameSheetQueryRequest = {
  sheet_url: string;
  question: string;
  worksheet?: string | null;
  cell_range?: string | null;
  max_preview_rows?: number;
};
