# Project 10: LangGraph Research Digest Agent

## Overview
A full-stack LangGraph-based research digest agent that autonomously searches arXiv, evaluates evidence sufficiency, and streams structured research digests to the browser in real-time.

## Architecture

### Backend (FastAPI + LangGraph)

#### 1. **Schemas** (`app/schemas/research_digest.py`)
- `ResearchPaper`: Individual paper metadata
- `ResearchDigest`: Complete structured digest with findings, trends, problems
- `ResearchDigestRequest`: User input (topic, max_iterations, min_evidence_papers)
- `ResearchDigestProgress`: Real-time streaming progress updates
- `ArxivSearchResult`: Search result wrapper

#### 2. **arXiv Tools** (`app/ai/arxiv_tools.py`)
- `ArxivSearchTool`: 
  - `search()`: Query arXiv with academic terminology
  - `rank_papers()`: Rank by relevance using keyword matching and recency
  - `dedup_papers()`: Remove duplicates

#### 3. **LangGraph Workflow** (`app/ai/research_digest_graph.py`)
**Nodes:**
- `generate_queries`: LLM generates 3-5 optimized search queries
- `search_arxiv`: Execute searches with all generated queries
- `rank_papers`: Score papers by relevance, recency, and metadata
- `evaluate_evidence`: Check if sufficient papers collected (with quality threshold)
- `generate_digest`: LLM synthesizes findings into structured digest
- `error_handler`: Graceful error recovery

**Conditional Edges:**
- `evaluate_evidence` → `generate` (evidence sufficient)
- `evaluate_evidence` → `refine` (need more papers, increment iteration)
- `evaluate_evidence` → `max_reached` (hit iteration limit or error)

**State Management:**
```python
ResearchState:
  - topic, search_queries, all_papers, ranked_papers
  - current_iteration, max_iterations, min_evidence_papers
  - is_evidence_sufficient, digest, error
```

#### 4. **Service Layer** (`app/services/research_digest_service.py`)
- `ResearchDigestService`:
  - `generate_digest()`: Single-shot generation
  - `generate_digest_stream()`: Async generator yielding NDJSON progress updates

#### 5. **API Endpoints** (`app/api/research.py`)
- `POST /api/research/digest` → Non-streaming response
- `POST /api/research/digest/stream` → Server-Sent Events (NDJSON)

### Frontend (React + TypeScript)

#### 1. **Types** (`src/types/research.ts`)
- TypeScript interfaces matching backend schemas

#### 2. **API Client** (`src/lib/apiClient.ts`)
- `generateResearchDigest()`: Non-streaming call
- `generateResearchDigestStream()`: Streaming with progress callback

#### 3. **Components**
- **ResearchPage.tsx**: Container component
- **ResearchDigestPanel.tsx**: Main form and orchestration
  - Topic input, max iterations, min evidence papers
  - Real-time progress streaming
  - Error handling with cancel button
- **ResearchProgressIndicator.tsx**: Visual progress display
  - Step timeline with icons
  - Papers found counter
  - Recent updates log
- **ResearchDigestResult.tsx**: Final digest display
  - Expandable sections (findings, papers, trends, problems)
  - Paper cards with links, authors, relevance scores
  - Beautiful formatting with Tailwind CSS

#### 4. **Navigation**
- Added "Research Digest" button to ChatPage mode selector
- Full integration with existing auth and routing

## Streaming Architecture

### Backend Streaming
- Each node in LangGraph can write progress via StreamWriter
- Service collects progress and yields NDJSON lines
- Each line: `ResearchDigestProgress` JSON + `\n`

### Frontend Streaming
- Fetch with `response.body.getReader()`
- Decode streaming text and parse NDJSON
- Update React state with each progress item
- Extract final digest from last progress message

## Data Flow

```
User Input (Topic)
    ↓
Generate Optimized Queries (LLM)
    ↓
Search arXiv with Queries (API)
    ↓
Rank Papers by Relevance (Scoring)
    ↓
Evaluate Evidence Sufficiency
    ├─ Sufficient? → Generate Digest
    ├─ Insufficient? → Go to next iteration
    └─ Max iterations? → Generate from what we have
    ↓
Generate Structured Digest (LLM)
    ↓
Stream Progress Updates to Frontend
    ↓
Display Results in React
```

## Key Features

### 1. **Evidence Sufficiency Checking**
- Minimum papers threshold (default 5)
- Average relevance score threshold (0.4)
- Configurable max iterations (1-10)
- Automatic query refinement loop

### 2. **Real-Time Streaming**
- JSON-based progress format
- Current step, iteration count, papers found
- Status messages for UI display
- Final digest included in last message

### 3. **Robust Error Handling**
- Try-catch blocks around arXiv API calls
- Graceful degradation (return empty results)
- Fallback digest if generation fails
- User-facing error messages with cancel option

### 4. **LLM Integration**
- Temperature 0.3 (consistent, focused)
- ReAct format for query generation
- JSON response parsing with fallback
- Regex extraction if parsing fails

### 5. **Paper Ranking**
- Keyword matching in title/summary
- Recency boost (< 1 year)
- Extra boost for very recent papers (< 30 days)
- Deduplication by URL

## Configuration

### Environment Variables (`.env`)
```
OPENAI_API_KEY=...           # For ChatOpenAI
LITELLM_PROXY_URL=...        # Alternative LLM routing
LITELLM_VIRTUAL_KEY=...      # Authentication
```

### Defaults (can be overridden by user)
- `max_iterations`: 3
- `min_evidence_papers`: 5
- `arxiv_max_results`: 20 per query

## Testing

### Backend
```bash
# Test arXiv search
python -m pytest app/tests/test_arxiv_tools.py

# Test workflow
python -m pytest app/tests/test_research_digest_graph.py
```

### Frontend
```bash
# Type checking
npm run type-check

# Dev server
npm run dev
```

## Performance Considerations

1. **arXiv API**: ~1-2 sec per query × 3-5 queries
2. **LLM Calls**: ~2-3 sec for query generation + digest generation
3. **Total Typical Time**: 15-30 seconds for single iteration
4. **Multi-iteration**: 30-60+ seconds for 3 iterations

## Future Enhancements

1. **WebSocket Support**: Replace SSE with WebSocket for bidirectional communication
2. **Paper Caching**: Cache searches to avoid re-querying
3. **Filtering**: Allow filtering by year, author, topic tags
4. **Export**: PDF/Markdown export of digests
5. **Citations**: Format references in BibTeX/APA
6. **Search History**: Save and reuse previous searches
7. **Collaborative Digest**: Multi-user research project aggregation

## Dependencies Added

```
langgraph          # Graph-based workflow orchestration
arxiv              # arXiv API client
feedparser         # RSS feed parsing (for arxiv results)
```

All dependencies pinned in `backend/requirements.txt`.

## Integration Points

- **Auth**: Uses existing JWT + `get_current_user()` dependency
- **LLM**: Integrated with LiteLLM proxy (same as other agents)
- **Frontend**: Follows existing Tailwind + React patterns
- **API**: Registered in `backend/app/main.py`
