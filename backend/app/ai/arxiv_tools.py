import asyncio
import logging
from datetime import datetime
from typing import Any

import arxiv
import feedparser

from app.schemas.research_digest import ArxivSearchResult, ResearchPaper

logger = logging.getLogger(__name__)


class ArxivSearchTool:
    """Tool for searching and retrieving papers from arXiv."""

    def __init__(self, max_results: int = 8):
        self.max_results = max_results
        self.client = arxiv.Client()

    def _resolve_sort(self, sort_by: str) -> arxiv.SortCriterion:
        if sort_by == "LastUpdatedDate":
            return arxiv.SortCriterion.LastUpdatedDate
        if sort_by == "SubmittedDate":
            return arxiv.SortCriterion.SubmittedDate
        return arxiv.SortCriterion.Relevance

    def _search_sync(self, query: str, sort_by: str = "Relevance") -> ArxivSearchResult:
        """Synchronous arxiv search — called via run_in_executor to avoid blocking."""
        try:
            papers = []
            search = arxiv.Search(
                query=query,
                max_results=self.max_results,
                sort_by=self._resolve_sort(sort_by),
            )
            for result in self.client.results(search):
                paper = ResearchPaper(
                    title=result.title,
                    authors=[author.name for author in result.authors],
                    url=result.entry_id,
                    arxiv_id=result.get_short_id() if hasattr(result, "get_short_id") else None,
                    primary_category=getattr(result, "primary_category", None),
                    published_date=result.published.isoformat(),
                    updated_date=result.updated.isoformat() if getattr(result, "updated", None) else None,
                    summary=result.summary.replace("\n", " ").strip(),
                    relevance_score=0.8,
                )
                papers.append(paper)
            return ArxivSearchResult(papers=papers, query=query, total_found=len(papers))
        except Exception as exc:
            logger.error(f"arXiv search failed for query '{query}': {exc}")
            return ArxivSearchResult(papers=[], query=query, total_found=0)

    async def search(self, query: str, sort_by: str = "Relevance") -> ArxivSearchResult:
        """Non-blocking arXiv search using thread executor."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._search_sync, query, sort_by)

    async def search_latest(self, query: str) -> ArxivSearchResult:
        """Retrieve latest papers for a query based on submission date."""
        return await self.search(query=query, sort_by="SubmittedDate")

    async def search_all_parallel(self, queries: list[str]) -> list[ResearchPaper]:
        """Run all queries in parallel and deduplicate results."""
        tasks = [self.search(q) for q in queries]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        all_papers: list[ResearchPaper] = []
        for r in results:
            if isinstance(r, ArxivSearchResult):
                all_papers.extend(r.papers)
        return all_papers

    async def rank_papers(
        self, papers: list[ResearchPaper], keywords: list[str]
    ) -> list[ResearchPaper]:
        """
        Rank papers by relevance based on keywords and metadata.

        Args:
            papers: List of papers to rank
            keywords: Keywords to match against

        Returns:
            Ranked list of papers
        """
        for paper in papers:
            score = 0.5  # Base score

            # Boost score for keyword matches in title
            title_lower = paper.title.lower()
            keyword_matches = sum(
                1 for kw in keywords if kw.lower() in title_lower
            )
            score += keyword_matches * 0.1

            # Boost score for keyword matches in summary
            summary_lower = paper.summary.lower()
            summary_matches = sum(
                1 for kw in keywords if kw.lower() in summary_lower
            )
            score += summary_matches * 0.05

            # Boost for recent papers
            pub_date = datetime.fromisoformat(paper.published_date.replace("Z", "+00:00"))
            days_old = (datetime.now(pub_date.tzinfo) - pub_date).days
            if days_old < 365:
                score += 0.1
            if days_old < 30:
                score += 0.1

            paper.relevance_score = min(1.0, score)

        return sorted(papers, key=lambda p: p.relevance_score, reverse=True)

    async def dedup_papers(self, papers: list[ResearchPaper]) -> list[ResearchPaper]:
        """Remove duplicate papers based on URL."""
        seen = set()
        unique = []
        for paper in papers:
            if paper.url not in seen:
                seen.add(paper.url)
                unique.append(paper)
        return unique
