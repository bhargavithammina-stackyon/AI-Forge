export interface ResearchPaper {
  title: string;
  authors: string[];
  url: string;
  arxiv_id?: string | null;
  primary_category?: string | null;
  published_date: string;
  updated_date?: string | null;
  summary: string;
  relevance_score: number;
}

export interface ResearchDigest {
  title: string;
  summary: string;
  topic_overview?: string;
  key_findings: string[];
  important_papers: ResearchPaper[];
  technical_insights?: string[];
  trends: string[];
  limitations?: string[];
  future_scope?: string[];
  final_summary?: string;
  open_problems: string[];
  references: string[];
  papers_analyzed: number;
  search_iterations: number;
}

export interface ResearchDigestRequest {
  topic: string;
  max_iterations?: number;
  min_evidence_papers?: number;
  conversation_id?: string;
  follow_up_question?: string;
  conversation_history?: string[];
}

export interface ResearchDigestProgress {
  step:
    | "searching"
    | "ranking"
    | "evaluating"
    | "generating"
    | "complete"
    | "error";
  current_iteration: number;
  papers_found: number;
  status_message: string;
  digest?: ResearchDigest | null;
}
