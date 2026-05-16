from pydantic import BaseModel, Field


class ResearchPaper(BaseModel):
    title: str
    authors: list[str]
    url: str
    arxiv_id: str | None = None
    primary_category: str | None = None
    published_date: str
    updated_date: str | None = None
    summary: str
    relevance_score: float = Field(..., ge=0, le=1)


class ResearchDigest(BaseModel):
    title: str
    summary: str = ""
    topic_overview: str = ""
    key_findings: list[str] = Field(default_factory=list)
    important_papers: list[ResearchPaper] = Field(default_factory=list)
    technical_insights: list[str] = Field(default_factory=list)
    trends: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    future_scope: list[str] = Field(default_factory=list)
    final_summary: str = ""
    # Backward-compatible fields retained for existing consumers.
    open_problems: list[str] = Field(default_factory=list)
    references: list[str] = Field(default_factory=list)
    papers_analyzed: int
    search_iterations: int


class ResearchDigestRequest(BaseModel):
    topic: str = Field(..., min_length=1, max_length=500)
    max_iterations: int = Field(default=3, ge=1, le=10)
    min_evidence_papers: int = Field(default=5, ge=1, le=50)
    conversation_id: str | None = None
    follow_up_question: str | None = Field(default=None, max_length=1000)
    conversation_history: list[str] = Field(default_factory=list)


class ResearchDigestProgress(BaseModel):
    step: str  # "searching", "ranking", "evaluating", "generating", "complete"
    current_iteration: int
    papers_found: int
    status_message: str
    digest: ResearchDigest | None = None


class ArxivSearchResult(BaseModel):
    papers: list[ResearchPaper]
    query: str
    total_found: int
