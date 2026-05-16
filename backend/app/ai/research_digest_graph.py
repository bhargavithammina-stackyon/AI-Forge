import logging
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import StreamWriter

from app.ai.arxiv_tools import ArxivSearchTool
from app.ai.llm import get_chat_llm
from app.schemas.research_digest import (
    ResearchDigest,
    ResearchPaper,
    ResearchDigestProgress,
)

logger = logging.getLogger(__name__)


class ResearchState(TypedDict):
    """State maintained across the research workflow."""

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


class ResearchDigestGraph:
    """LangGraph-based orchestration for research digest generation."""

    def __init__(self):
        self.llm, _ = get_chat_llm()
        self.arxiv_tool = ArxivSearchTool(max_results=8)
        self.graph = self._build_graph()

    def _build_graph(self) -> StateGraph:
        """Build the LangGraph workflow with nodes and edges."""
        workflow = StateGraph(ResearchState)

        # Add nodes
        workflow.add_node("generate_queries", self.generate_search_queries)
        workflow.add_node("search_arxiv", self.search_arxiv)
        workflow.add_node("rank_papers", self.rank_papers)
        workflow.add_node("evaluate_evidence", self.evaluate_evidence)
        workflow.add_node("generate_digest", self.generate_digest)
        workflow.add_node("error_handler", self.handle_error)

        # Define start and transitions
        workflow.add_edge(START, "generate_queries")
        workflow.add_edge("generate_queries", "search_arxiv")
        workflow.add_edge("search_arxiv", "rank_papers")
        workflow.add_edge("rank_papers", "evaluate_evidence")

        # Conditional edges based on evidence sufficiency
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

    async def generate_search_queries(
        self, state: ResearchState, write: StreamWriter | None = None
    ) -> ResearchState:
        """Generate optimized search queries for arXiv."""
        logger.info(f"Generating search queries for topic: {state['topic']}")

        if write:
            write(
                ResearchDigestProgress(
                    step="searching",
                    current_iteration=state["current_iteration"],
                    papers_found=len(state["all_papers"]),
                    status_message="Generating optimized search queries...",
                )
            )

        prompt = f"""You are a research query optimization expert. Generate exactly 3 diverse, specific search queries for arXiv to find papers about: "{state['topic']}"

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
            # Cap to 3 queries to keep latency low
            state["search_queries"] = queries[:3] if queries else [state["topic"]]
            logger.info(f"Generated {len(state['search_queries'])} search queries")
        except Exception as exc:
            logger.error(f"Failed to generate queries (using topic as fallback): {exc}")
            # Fallback: use the topic and simple keyword variants directly
            topic = state["topic"]
            words = topic.split()
            state["search_queries"] = [
                topic,
                " ".join(words[:3]) if len(words) > 3 else topic,
                f"survey {topic}",
            ]

        return state

    async def search_arxiv(
        self, state: ResearchState, write: StreamWriter | None = None
    ) -> ResearchState:
        """Search arXiv for papers using generated queries."""
        logger.info(
            f"Searching arXiv with {len(state['search_queries'])} queries (iteration {state['current_iteration']})"
        )

        if write:
            write(
                ResearchDigestProgress(
                    step="searching",
                    current_iteration=state["current_iteration"],
                    papers_found=len(state["all_papers"]),
                    status_message=f"Searching arXiv with {len(state['search_queries'])} queries...",
                )
            )

        try:
            # Run all queries in parallel for speed
            all_papers = await self.arxiv_tool.search_all_parallel(state["search_queries"])
            state["all_papers"].extend(all_papers)

            # Deduplicate
            state["all_papers"] = await self.arxiv_tool.dedup_papers(state["all_papers"])
            logger.info(f"Total unique papers after dedup: {len(state['all_papers'])}")

        except Exception as exc:
            logger.error(f"arXiv search failed: {exc}")
            state["error"] = str(exc)

        return state

    async def rank_papers(
        self, state: ResearchState, write: StreamWriter | None = None
    ) -> ResearchState:
        """Rank papers by relevance."""
        logger.info(f"Ranking {len(state['all_papers'])} papers")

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
            keywords = state["topic"].split()
            state["ranked_papers"] = await self.arxiv_tool.rank_papers(
                state["all_papers"], keywords
            )
            # Keep top papers
            state["ranked_papers"] = state["ranked_papers"][:50]
            logger.info(
                f"Ranked papers. Top relevance score: {state['ranked_papers'][0].relevance_score if state['ranked_papers'] else 0}"
            )
        except Exception as exc:
            logger.error(f"Paper ranking failed: {exc}")
            state["error"] = str(exc)

        return state

    async def evaluate_evidence(
        self, state: ResearchState, write: StreamWriter | None = None
    ) -> ResearchState:
        """Evaluate if sufficient evidence has been collected."""
        logger.info(
            f"Evaluating evidence: {len(state['ranked_papers'])} papers vs {state['min_evidence_papers']} minimum"
        )

        if write:
            write(
                ResearchDigestProgress(
                    step="evaluating",
                    current_iteration=state["current_iteration"],
                    papers_found=len(state["ranked_papers"]),
                    status_message="Evaluating evidence sufficiency...",
                )
            )

        # Evaluate based on:
        # 1. Number of papers
        # 2. Average relevance score
        # 3. Diversity of papers

        has_enough_papers = len(state["ranked_papers"]) >= state["min_evidence_papers"]

        if has_enough_papers:
            avg_relevance = (
                sum(p.relevance_score for p in state["ranked_papers"])
                / len(state["ranked_papers"])
            )
            has_good_quality = avg_relevance >= 0.4
            is_sufficient = has_good_quality
            logger.info(
                f"Evidence evaluation: papers={len(state['ranked_papers'])}, avg_relevance={avg_relevance:.2f}, sufficient={is_sufficient}"
            )
        else:
            is_sufficient = False
            logger.info(
                f"Insufficient papers: {len(state['ranked_papers'])} < {state['min_evidence_papers']}"
            )

        state["is_evidence_sufficient"] = is_sufficient
        return state

    async def generate_digest(
        self, state: ResearchState, write: StreamWriter | None = None
    ) -> ResearchState:
        """Generate the final research digest."""
        logger.info("Generating research digest")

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
                [f"- {p.title} ({p.published_date[:4]}) - {p.summary[:200]}"
                 for p in top_papers]
            )

            prompt = f"""Based on these research papers about "{state['topic']}", generate a structured research digest in JSON format:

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
                digest_data = json.loads(response.content)
            except json.JSONDecodeError:
                # Fallback if JSON parsing fails
                digest_data = {
                    "title": f"Research Digest: {state['topic']}",
                    "topic_overview": "A comprehensive review of recent research findings.",
                    "key_findings": ["Active research area with multiple approaches"],
                    "technical_insights": ["Benchmarks and reproducibility details vary widely across papers"],
                    "trends": ["Increased focus on practical applications"],
                    "limitations": ["Scalability and efficiency improvements needed"],
                    "future_scope": ["Need stronger real-world evaluation and robust benchmarks"],
                    "final_summary": "The field is progressing quickly but still needs stronger validation and deployment readiness.",
                    "references": [p.title for p in top_papers[:3]],
                }

            topic_overview = digest_data.get("topic_overview") or digest_data.get("summary", "")
            final_summary = digest_data.get("final_summary") or topic_overview
            limitations = digest_data.get("limitations", []) or digest_data.get("open_problems", [])
            future_scope = digest_data.get("future_scope", []) or digest_data.get("open_problems", [])

            state["digest"] = ResearchDigest(
                title=digest_data.get("title", f"Research Digest: {state['topic']}"),
                summary=topic_overview,
                topic_overview=topic_overview,
                key_findings=digest_data.get("key_findings", []),
                important_papers=top_papers,
                technical_insights=digest_data.get("technical_insights", []),
                trends=digest_data.get("trends", []),
                limitations=limitations,
                future_scope=future_scope,
                final_summary=final_summary,
                open_problems=digest_data.get("open_problems", limitations),
                references=digest_data.get("references", []),
                papers_analyzed=len(state["ranked_papers"]),
                search_iterations=state["current_iteration"],
            )

            logger.info("Research digest generated successfully")

        except Exception as exc:
            logger.error(f"Digest generation failed: {exc}")
            state["error"] = str(exc)
            # Create fallback digest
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

    async def handle_error(self, state: ResearchState) -> ResearchState:
        """Handle errors in the workflow."""
        logger.error(f"Error in workflow: {state['error']}")
        return state

    def should_generate_digest(self, state: ResearchState) -> str:
        """Determine whether to generate digest, refine query, or stop."""
        if state["is_evidence_sufficient"]:
            return "generate"

        if state["current_iteration"] >= state["max_iterations"]:
            logger.info("Max iterations reached")
            return "max_reached"

        logger.info("Evidence insufficient, refining queries")
        state["current_iteration"] += 1
        return "refine"

    async def run_async(
        self, topic: str, write: StreamWriter | None = None, **kwargs: Any
    ) -> ResearchDigest:
        """Run the research workflow asynchronously with streaming."""
        initial_state: ResearchState = {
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
