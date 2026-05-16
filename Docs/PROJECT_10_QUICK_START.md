# Project 10: Quick Start Guide

## Installation ✓

Dependencies have been added to `backend/requirements.txt`:
- `langgraph` - Graph-based workflow orchestration
- `arxiv` - arXiv API client
- `feedparser` - Feed parsing support

**Install:**
```bash
cd backend
pip install -r requirements.txt
```

## Backend Code Structure

```
backend/app/
├── ai/
│   ├── arxiv_tools.py              # arXiv search and ranking
│   └── research_digest_graph.py     # LangGraph workflow definition
├── api/
│   └── research.py                 # API endpoints (/api/research/*)
├── schemas/
│   └── research_digest.py           # Pydantic models
└── services/
    └── research_digest_service.py   # Orchestration layer
```

## Frontend Code Structure

```
frontend/src/
├── components/research/
│   ├── ResearchDigestPanel.tsx       # Main form & orchestration
│   ├── ResearchProgressIndicator.tsx # Real-time progress display
│   └── ResearchDigestResult.tsx      # Final digest formatting
├── types/
│   └── research.ts                   # TypeScript interfaces
├── pages/
│   └── ResearchPage.tsx              # Container component
└── lib/
    └── apiClient.ts                  # API client methods (added)
```

## Running the System

### 1. Backend
```bash
cd backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001 --reload
```

The research API endpoints will be available at:
- `POST /api/research/digest` - Generate digest (non-streaming)
- `POST /api/research/digest/stream` - Generate with real-time progress

### 2. Frontend
```bash
cd frontend
npm run dev
```

Then navigate to `http://localhost:5173` and click the **"Research Digest"** button in the toolbar.

## Using the Agent

1. **Enter a research topic** (e.g., "quantum error correction", "transformers in NLP")
2. **Adjust settings** (optional):
   - Max iterations: 1-10 (default 3)
   - Min evidence papers: 1-50 (default 5)
3. **Click "Generate Research Digest"**
4. **Watch real-time progress** as it:
   - Generates search queries
   - Searches arXiv
   - Ranks papers by relevance
   - Evaluates evidence sufficiency (may loop)
   - Generates structured digest
5. **View results** with expandable sections:
   - Key findings
   - Important papers (with links)
   - Emerging trends
   - Open problems
   - References

## API Examples

### Non-Streaming (Simple)
```bash
curl -X POST http://localhost:8001/api/research/digest \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "topic": "quantum computing",
    "max_iterations": 3,
    "min_evidence_papers": 5
  }'
```

### Streaming (Real-Time Progress)
```bash
curl -N -X POST http://localhost:8001/api/research/digest/stream \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "topic": "machine learning safety",
    "max_iterations": 3,
    "min_evidence_papers": 5
  }'
```

Each line is a JSON `ResearchDigestProgress` object with:
- `step`: "searching" | "ranking" | "evaluating" | "generating" | "complete"
- `current_iteration`: Current iteration number
- `papers_found`: Total papers found so far
- `status_message`: Human-readable status
- `digest`: (optional) Complete `ResearchDigest` in final message

## How It Works

### LangGraph Workflow
```
generate_queries ──→ search_arxiv ──→ rank_papers ──→ evaluate_evidence ──┐
                                                           ↓             ↓
                                                    (sufficient?)  (max_reached?)
                                                           │             │
                                                        YES│             │NO
                                                           ↓             ↓
                                                     generate_digest  refine
                                                           ↓             ↓
                                                          END ← generate_queries
```

**Key Feature: Conditional Looping**
- If evidence insufficient after search, automatically refine queries and search again
- Up to `max_iterations` times
- Once sufficient papers collected OR max iterations reached, generate final digest

### Evidence Sufficiency Criteria
1. **Paper Count**: Must have ≥ `min_evidence_papers`
2. **Quality**: Average relevance score ≥ 0.4
3. **Iteration Limit**: Stop after `max_iterations`

### Streaming to Frontend
- Each LangGraph node can emit progress
- Backend service collects and formats as NDJSON
- Frontend decodes streaming JSON, updates UI
- Final digest included in last progress message

## Troubleshooting

### Dependencies Missing
```bash
# Reinstall specific packages
pip install langgraph arxiv feedparser

# Or full reinstall
pip install -r requirements.txt --force-reinstall
```

### arXiv API Slow
- Normal: 1-2 sec per query
- If very slow: May be rate limited; try fewer queries or reduce max_results

### LLM Not Responding
- Check LiteLLM proxy is running
- Verify `OPENAI_API_KEY` or `LITELLM_VIRTUAL_KEY` in `.env`
- Check models in `backend/app/core/config.py`

### Frontend Not Showing Progress
- Open browser DevTools → Console for errors
- Verify streaming endpoint is `/api/research/digest/stream`
- Check Authorization header is set (Bearer token)

## Performance Tips

1. **Faster results**: Set `max_iterations=1` and `min_evidence_papers=3`
2. **Better quality**: Set `max_iterations=5` and `min_evidence_papers=10`
3. **Specific topics**: Better search terms = faster convergence
4. **Broad topics**: May need multiple iterations to gather evidence

## Files Modified/Created

✅ `backend/requirements.txt` - Added langgraph, arxiv, feedparser
✅ `backend/app/schemas/research_digest.py` - NEW
✅ `backend/app/ai/arxiv_tools.py` - NEW
✅ `backend/app/ai/research_digest_graph.py` - NEW
✅ `backend/app/services/research_digest_service.py` - NEW
✅ `backend/app/api/research.py` - NEW
✅ `backend/app/main.py` - MODIFIED (added research router)
✅ `frontend/src/types/research.ts` - NEW
✅ `frontend/src/lib/apiClient.ts` - MODIFIED (added research methods)
✅ `frontend/src/pages/ResearchPage.tsx` - NEW
✅ `frontend/src/components/research/ResearchDigestPanel.tsx` - NEW
✅ `frontend/src/components/research/ResearchProgressIndicator.tsx` - NEW
✅ `frontend/src/components/research/ResearchDigestResult.tsx` - NEW
✅ `frontend/src/pages/ChatPage.tsx` - MODIFIED (added research mode)

## Next Steps (Optional Enhancements)

- [ ] Add WebSocket support for lower latency
- [ ] Cache search results to avoid duplicates
- [ ] Export digest to PDF/Markdown
- [ ] Add citation formatting (BibTeX, APA)
- [ ] Save research history per user
- [ ] Collaborative multi-user research projects
- [ ] Advanced filtering (date range, author, etc.)
- [ ] Custom ranking algorithms
