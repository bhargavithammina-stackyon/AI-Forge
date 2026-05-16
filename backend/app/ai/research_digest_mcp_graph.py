import logging
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import StreamWriter

from app.ai.arxiv_tools import ArxivSearchTool
from app.ai.llm import get_chat_llm
from app.mcp.arxiv_client import MCPArxivClient
from app.schemas.research_digest import (
    ResearchDigest,
    ResearchDigestProgress,
    ResearchPaper,
)

logger = logging.getLogger(__name__)


class ResearchMCPState(TypedDict):
    topic: str
    search_queries: list[str]
    all_papers: list[ResearchPaper]
    ranked_papers: list[ResearchPaper]
    current_iteration: int
    max_iterations: int
    min_evidence_papers: int
    conversation_history: list[str]
    follow_up_question: str | None
    is_evidence_sufficient: bool
    digest: ResearchDigest | None
    error: str | None


class ResearchDigestMCPGraph:
    """Project 12 graph: same orchestration as Project 10, arXiv calls via MCP."""

    def __init__(self):
        self.llm, _ = get_chat_llm()
        self.mcp_arxiv = MCPArxivClient(timeout_seconds=20, max_retries=2)
        self._direct_arxiv = ArxivSearchTool(max_results=8)  # fallback when MCP server is unreachable
        self.graph = self._build_graph()

    def _build_graph(self):
        workflow = StateGraph(ResearchMCPState)

        workflow.add_node("generate_queries", self.generate_search_queries)
        workflow.add_node("search_arxiv", self.search_arxiv_mcp)
        workflow.add_node("rank_papers", self.rank_papers)
        workflow.add_node("evaluate_evidence", self.evaluate_evidence)
        workflow.add_node("generate_digest", self.generate_digest)
        workflow.add_node("error_handler", self.handle_error)

        workflow.add_edge(START, "generate_queries")
        workflow.add_edge("generate_queries", "search_arxiv")
        workflow.add_edge("search_arxiv", "rank_papers")
        workflow.add_edge("rank_papers", "evaluate_evidence")

        workflow.add_conditional_edges(
            "evaluate_evidence",
            self.should_generate_digest,
            {
                "generate": "generate_digest",
                "refine": "generate_queries",
                "max_reached": "generate_digest",
            },
        )

        workflow.add_edge("generate_digest", END)
        workflow.add_edge("error_handler", END)

        return workflow.compile()

    async def generate_search_queries(self, state: ResearchMCPState, write: StreamWriter | None = None):
        if write:
            write(
                ResearchDigestProgress(
                    step="searching",
                    current_iteration=state["current_iteration"],
                    papers_found=len(state["all_papers"]),
                    status_message="Generating optimized search queries...",
                )
            )

        prompt = f"""You are a research query optimization expert. Generate exactly 3 diverse, specific search queries for arXiv to find papers about: \"{state['topic']}\"

Conversation context for this research session:
{state['conversation_history'][-4:] if state['conversation_history'] else 'No prior context.'}

Current follow-up question:
{state.get('follow_up_question') or 'None'}

Return only the queries as a numbered list, one per line. Make queries specific and use proper academic terminology.

Example format:
1. quantum computing error correction
2. topological quantum error correction codes
3. surface codes quantum computing"""

        try:
            response = await self.llm.ainvoke(prompt)
            queries = [
                q.strip().split(". ", 1)[-1]
                for q in response.content.split("\n")
                if q.strip() and q[0].isdigit()
            ]
            state["search_queries"] = queries[:3] if queries else [state["topic"]]
        except Exception as exc:
            logger.error("Failed to generate search queries: %s", exc)
            topic = state["topic"]
            words = topic.split()
            state["search_queries"] = [
                topic,
                " ".join(words[:3]) if len(words) > 3 else topic,
                f"survey {topic}",
            ]

        return state

    async def search_arxiv_mcp(self, state: ResearchMCPState, write: StreamWriter | None = None):
        if write:
            write(
                ResearchDigestProgress(
                    step="searching",
                    current_iteration=state["current_iteration"],
                    papers_found=len(state["all_papers"]),
                    status_message="Calling arXiv via MCP...",
                )
            )

        use_direct_fallback = False
        try:
            gathered: list[ResearchPaper] = []
            for q in state["search_queries"]:
                papers = await self.mcp_arxiv.search_arxiv(query=q, max_results=8)
                for p in papers:
                    try:
                        arxiv_id = p.get("arxiv_id") or ""
                        url = (
                            p.get("url")
                            or (f"https://arxiv.org/abs/{arxiv_id}" if arxiv_id else "")
                        )
                        published_date = (
                            p.get("published_date")
                            or p.get("published")
                            or ""
                        )
                        gathered.append(
                            ResearchPaper(
                                title=p.get("title", "Untitled"),
                                authors=p.get("authors", []),
                                url=url,
                                arxiv_id=arxiv_id or None,
                                primary_category=p.get("primary_category"),
                                published_date=published_date,
                                updated_date=p.get("updated_date"),
                                summary=p.get("summary", ""),
                                relevance_score=float(p.get("relevance_score", 0.8)),
                            )
                        )
                    except Exception:
                        continue

        except Exception as exc:
            logger.warning("MCP arXiv search failed, falling back to direct arXiv: %s", exc)
            use_direct_fallback = True

        if use_direct_fallback:
            try:
                gathered = await self._direct_arxiv.search_all_parallel(state["search_queries"])
                logger.info("Direct arXiv fallback returned %d papers", len(gathered))
            except Exception as fallback_exc:
                logger.error("Direct arXiv fallback also failed: %s", fallback_exc)
                gathered = []
                state["error"] = str(fallback_exc)

        if gathered:
            seen: set[str] = set()
            unique: list[ResearchPaper] = []
            for paper in gathered:
                key = paper.arxiv_id or paper.url
                if key and key not in seen:
                    seen.add(key)
                    unique.append(paper)
            state["all_papers"].extend(unique)

        return state

    async def rank_papers(self, state: ResearchMCPState, write: StreamWriter | None = None):
        if write:
            write(
                ResearchDigestProgress(
                    step="ranking",
                    current_iteration=state["current_iteration"],
                    papers_found=len(state["all_papers"]),
                    status_message="Ranking papers by relevance...",
                )
            )

        try:
            keywords = [k.lower() for k in state["topic"].split()]
            ranked: list[ResearchPaper] = []
            for paper in state["all_papers"]:
                score = 0.5
                title = paper.title.lower()
                summary = paper.summary.lower()
                score += 0.1 * sum(1 for kw in keywords if kw in title)
                score += 0.05 * sum(1 for kw in keywords if kw in summary)
                paper.relevance_score = min(1.0, score)
                ranked.append(paper)

            state["ranked_papers"] = sorted(ranked, key=lambda p: p.relevance_score, reverse=True)[:50]
        except Exception as exc:
            logger.error("Ranking failed: %s", exc)
            state["error"] = str(exc)

        return state

    async def evaluate_evidence(self, state: ResearchMCPState, write: StreamWriter | None = None):
        if write:
            write(
                ResearchDigestProgress(
                    step="evaluating",
                    current_iteration=state["current_iteration"],
                    papers_found=len(state["ranked_papers"]),
                    status_message="Evaluating evidence sufficiency...",
                )
            )

        has_enough = len(state["ranked_papers"]) >= state["min_evidence_papers"]
        if has_enough and state["ranked_papers"]:
            avg = sum(p.relevance_score for p in state["ranked_papers"]) / len(state["ranked_papers"])
            state["is_evidence_sufficient"] = avg >= 0.4
        else:
            state["is_evidence_sufficient"] = False

        return state

    async def generate_digest(self, state: ResearchMCPState, write: StreamWriter | None = None):
        if write:
            write(
                ResearchDigestProgress(
                    step="generating",
                    current_iteration=state["current_iteration"],
                    papers_found=len(state["ranked_papers"]),
                    status_message="Generating structured research digest...",
                )
            )

        try:
            top_papers = state["ranked_papers"][:10]
            papers_text = "\n".join(
                [f"- {p.title} ({(p.published_date or '')[:4]}) - {p.summary[:200]}" for p in top_papers]
            )

            prompt = f"""Based on these research papers about \"{state['topic']}\", generate a structured research digest in JSON format:

Papers:
{papers_text}

Conversation context for continuity:
{state['conversation_history'][-8:] if state['conversation_history'] else 'No prior context.'}

Current follow-up focus:
{state.get('follow_up_question') or 'None'}

Return a JSON object with these fields:
- title: Brief title for the digest
- topic_overview: concise overview of the topic (2-3 sentences)
- key_findings: List of 3-5 key findings
- technical_insights: List of 3-5 technical insights (methods, architectures, benchmarks)
- trends: List of 3-5 research trends
- limitations: List of 3-5 limitations, caveats, or risks seen across papers
- future_scope: List of 3-5 future directions
- final_summary: concise final summary (2-3 sentences)
- references: List of 3-5 key reference papers to read first

Focus on being concise, insightful, and actionable."""

            response = await self.llm.ainvoke(prompt)

            import json

            try:
                data = json.loads(response.content)
            except json.JSONDecodeError:
                data = {
                    "title": f"Research Digest: {state['topic']}",
                    "topic_overview": "A comprehensive review of recent research findings.",
                    "key_findings": ["Active research area with multiple approaches"],
                    "technical_insights": ["Benchmarks and reproducibility details vary widely across papers"],
                    "trends": ["Increased focus on practical applications"],
                    "limitations": ["Scalability and efficiency improvements needed"],
                    "future_scope": ["Need stronger real-world evaluation and robust benchmarks"],
                    "final_summary": "The field is progressing quickly but still needs stronger validation.",
                    "references": [p.title for p in top_papers[:3]],
                }

            topic_overview = data.get("topic_overview") or data.get("summary", "")
            final_summary = data.get("final_summary") or topic_overview
            limitations = data.get("limitations", [])
            future_scope = data.get("future_scope", [])

            state["digest"] = ResearchDigest(
                title=data.get("title", f"Research Digest: {state['topic']}"),
                summary=topic_overview,
                topic_overview=topic_overview,
                key_findings=data.get("key_findings", []),
                important_papers=top_papers,
                technical_insights=data.get("technical_insights", []),
                trends=data.get("trends", []),
                limitations=limitations,
                future_scope=future_scope,
                final_summary=final_summary,
                open_problems=data.get("open_problems", limitations),
                references=data.get("references", []),
                papers_analyzed=len(state["ranked_papers"]),
                search_iterations=state["current_iteration"],
            )
        except Exception as exc:
            logger.error("Digest generation failed: %s", exc)
            state["error"] = str(exc)
            state["digest"] = ResearchDigest(
                title=f"Research Summary: {state['topic']}",
                summary="Research compilation based on arXiv papers.",
                topic_overview="Research compilation based on arXiv papers.",
                key_findings=[],
                important_papers=state["ranked_papers"][:5],
                technical_insights=[],
                trends=[],
                limitations=[],
                future_scope=[],
                final_summary="Insufficient information to produce a complete structured digest.",
                open_problems=[],
                references=[],
                papers_analyzed=len(state["ranked_papers"]),
                search_iterations=state["current_iteration"],
            )

        return state

    async def handle_error(self, state: ResearchMCPState):
        return state

    def should_generate_digest(self, state: ResearchMCPState):
        if state["is_evidence_sufficient"]:
            return "generate"
        if state["current_iteration"] >= state["max_iterations"]:
            return "max_reached"
        state["current_iteration"] += 1
        return "refine"

    async def run_async(self, topic: str, write: StreamWriter | None = None, **kwargs: Any) -> ResearchDigest:
        initial_state: ResearchMCPState = {
            "topic": topic,
            "search_queries": [],
            "all_papers": [],
            "ranked_papers": [],
            "current_iteration": 1,
            "max_iterations": kwargs.get("max_iterations", 1),
            "min_evidence_papers": kwargs.get("min_evidence_papers", 3),
            "conversation_history": kwargs.get("conversation_history", []),
            "follow_up_question": kwargs.get("follow_up_question"),
            "is_evidence_sufficient": False,
            "digest": None,
            "error": None,
        }

        final_state = await self.graph.ainvoke(initial_state)

        if write:
            write(
                ResearchDigestProgress(
                    step="complete",
                    current_iteration=final_state["current_iteration"],
                    papers_found=len(final_state["ranked_papers"]),
                    status_message="Research digest completed!",
                    digest=final_state["digest"],
                )
            )

        return final_state["digest"] or ResearchDigest(
            title=topic,
            summary="No results generated",
            topic_overview="No results generated",
            key_findings=[],
            important_papers=[],
            technical_insights=[],
            trends=[],
            limitations=[],
            future_scope=[],
            final_summary="No results generated",
            open_problems=[],
            references=[],
            papers_analyzed=0,
            search_iterations=final_state["current_iteration"],
        )
