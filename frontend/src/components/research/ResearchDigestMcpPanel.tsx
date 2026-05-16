import React, { useEffect, useRef, useState } from "react";
import { generateResearchDigestMcpStream, getResearchDigestMcpHistory } from "../../lib/apiClient";
import { getAccessToken } from "../../lib/auth";
import {
  ResearchDigest,
  ResearchDigestProgress,
  ResearchDigestRequest,
} from "../../types/research";
import ResearchDigestResult from "./ResearchDigestResult";
import ResearchProgressIndicator from "./ResearchProgressIndicator";

type StreamState = "idle" | "streaming" | "complete" | "error";

type ResearchMcpHistoryItem = {
  id?: string;
  topic?: string;
  source?: string;
  conversation_id?: string | null;
  digest_json?: ResearchDigest;
  created_at?: string;
};

const ResearchDigestMcpPanel: React.FC = () => {
  const [topic, setTopic] = useState("");
  const [followUpQuestion, setFollowUpQuestion] = useState("");
  const [conversationHistory, setConversationHistory] = useState<string[]>([]);
  const [conversationId, setConversationId] = useState(() =>
    typeof crypto !== "undefined" && "randomUUID" in crypto
      ? crypto.randomUUID()
      : `${Date.now()}-research-mcp`
  );
  const [maxIterations, setMaxIterations] = useState(1);
  const [minEvidencePapers, setMinEvidencePapers] = useState(3);
  const [streamState, setStreamState] = useState<StreamState>("idle");
  const [progress, setProgress] = useState<ResearchDigestProgress[]>([]);
  const [digest, setDigest] = useState<ResearchDigest | null>(null);
  const [history, setHistory] = useState<ResearchMcpHistoryItem[]>([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const abortControllerRef = useRef<AbortController | null>(null);

  const loadHistory = async () => {
    try {
      const token = getAccessToken();
      if (!token) {
        return;
      }
      setHistoryLoading(true);
      const result = await getResearchDigestMcpHistory(token, 10);
      setHistory((result.items as ResearchMcpHistoryItem[]) || []);
    } catch (loadError) {
      console.warn("Failed to load MCP research history", loadError);
    } finally {
      setHistoryLoading(false);
    }
  };

  useEffect(() => {
    void loadHistory();
  }, []);

  const handleGenerateDigest = async () => {
    if (!topic.trim()) {
      setError("Please enter a research topic");
      return;
    }

    setStreamState("streaming");
    setError(null);
    setProgress([]);
    setDigest(null);
    abortControllerRef.current = new AbortController();

    try {
      const token = getAccessToken();
      if (!token) {
        throw new Error("Not authenticated");
      }

      const payload: ResearchDigestRequest = {
        topic,
        max_iterations: maxIterations,
        min_evidence_papers: minEvidencePapers,
        conversation_id: conversationId,
        follow_up_question: followUpQuestion.trim() || undefined,
        conversation_history: conversationHistory,
      };

      const result = await generateResearchDigestMcpStream(
        token,
        payload,
        (progressItem) => {
          setProgress((prev) => [...prev, progressItem]);
          if (progressItem.digest) {
            setDigest(progressItem.digest);
          }
          if (progressItem.step === "error") {
            setStreamState("error");
            setError(progressItem.status_message);
          }
        },
        abortControllerRef.current.signal,
      );

      setDigest(result);
      void loadHistory();
      setConversationHistory((prev) => {
        const next = [
          ...prev,
          `Topic: ${topic}`,
          followUpQuestion.trim() ? `Follow-up: ${followUpQuestion.trim()}` : "",
          `Digest summary: ${result.final_summary || result.topic_overview || result.summary}`,
        ].filter(Boolean);
        return next.slice(-30);
      });
      setFollowUpQuestion("");
      setStreamState("complete");
    } catch (err) {
      if (err instanceof Error && err.name === "AbortError") {
        setStreamState("idle");
        setError(null);
        return;
      }
      const message = err instanceof Error ? err.message : "Unknown error";
      setError(message);
      setStreamState("error");
    }
  };

  const handleCancel = () => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
    }
    setStreamState("idle");
    setProgress([]);
  };

  const latestProgress = progress[progress.length - 1];

  const formDisabled = streamState === "streaming";

  const renderHistoryCard = () => (
    <div className="bg-white rounded-lg shadow-md p-5 border border-gray-200 space-y-4">
      <div className="flex items-center justify-between gap-3">
        <div>
          <div className="text-sm font-semibold text-gray-900">Recent MCP History</div>
          <div className="text-xs text-gray-500">Persisted digest runs from the backend</div>
        </div>
        <button
          type="button"
          onClick={() => void loadHistory()}
          className="rounded-full border border-gray-300 px-3 py-1 text-xs font-semibold text-gray-700 transition hover:bg-gray-50"
        >
          Refresh
        </button>
      </div>

      {historyLoading ? (
        <div className="text-sm text-gray-500">Loading history...</div>
      ) : history.length === 0 ? (
        <div className="rounded-lg border border-dashed border-gray-300 bg-gray-50 px-4 py-3 text-sm text-gray-500">
          No MCP digests yet.
        </div>
      ) : (
        <div className="space-y-3 max-h-[28rem] overflow-auto pr-1">
          {history.map((item, index) => {
            const digestSummary = item.digest_json?.final_summary || item.digest_json?.topic_overview || item.digest_json?.summary || "No summary available";
            return (
              <button
                key={item.id || `${item.topic || "history"}-${index}`}
                type="button"
                onClick={() => {
                  if (item.digest_json) {
                    setDigest(item.digest_json);
                    setStreamState("complete");
                  }
                }}
                className="w-full rounded-xl border border-gray-200 bg-gray-50 p-4 text-left transition hover:border-blue-300 hover:bg-blue-50"
              >
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <div className="text-sm font-semibold text-gray-900">{item.topic || "Untitled topic"}</div>
                    <div className="mt-1 text-xs uppercase tracking-wide text-gray-500">
                      {item.source || "research_mcp"}
                    </div>
                  </div>
                  {item.created_at && (
                    <div className="text-xs text-gray-500">
                      {new Date(item.created_at).toLocaleDateString()}
                    </div>
                  )}
                </div>
                <div className="mt-3 line-clamp-3 text-sm text-gray-700">{digestSummary}</div>
              </button>
            );
          })}
        </div>
      )}
    </div>
  );

  return (
    <div className="w-full max-w-6xl mx-auto p-6 space-y-6">
      <div className="space-y-2">
        <h1 className="text-3xl font-bold text-gray-900">Research Digest Agent (MCP)</h1>
        <p className="text-gray-600">Parallel MCP-enabled research flow with dedicated history persistence</p>
        <div className="inline-flex items-center rounded-full border border-blue-200 bg-blue-50 px-3 py-1 text-xs font-semibold uppercase tracking-[0.12em] text-blue-700">
          MCP-powered
        </div>
      </div>

      <div className="grid gap-6 xl:grid-cols-[minmax(0,1.4fr)_minmax(340px,0.8fr)]">
        <div className="space-y-6">
          <div className="bg-white rounded-lg shadow-md p-6 space-y-4 border border-gray-200">
            <div className="space-y-2">
              <label htmlFor="topic-mcp" className="block text-sm font-medium text-gray-700">
                Research Topic
              </label>
              <input
                id="topic-mcp"
                type="text"
                placeholder="e.g., Multi-agent planning with retrieval augmentation"
                value={topic}
                onChange={(e) => setTopic(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !formDisabled) {
                    void handleGenerateDigest();
                  }
                }}
                disabled={formDisabled}
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:bg-gray-100"
              />
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <label htmlFor="maxIter-mcp" className="block text-sm font-medium text-gray-700">
                  Max Iterations
                </label>
                <input
                  id="maxIter-mcp"
                  type="number"
                  min="1"
                  max="10"
                  value={maxIterations}
                  onChange={(e) => setMaxIterations(Math.max(1, parseInt(e.target.value) || 1))}
                  disabled={formDisabled}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:bg-gray-100"
                />
              </div>

              <div className="space-y-2">
                <label htmlFor="minPapers-mcp" className="block text-sm font-medium text-gray-700">
                  Min Evidence Papers
                </label>
                <input
                  id="minPapers-mcp"
                  type="number"
                  min="1"
                  max="50"
                  value={minEvidencePapers}
                  onChange={(e) => setMinEvidencePapers(Math.max(1, parseInt(e.target.value) || 1))}
                  disabled={formDisabled}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:bg-gray-100"
                />
              </div>
            </div>

            <button
              onClick={() => void handleGenerateDigest()}
              disabled={formDisabled || !topic.trim()}
              className="w-full bg-blue-600 text-white py-2 px-4 rounded-lg font-medium hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
            >
              Generate MCP Research Digest
            </button>

            <div className="space-y-2">
              <label htmlFor="followup-mcp" className="block text-sm font-medium text-gray-700">
                Follow-up Focus (Optional)
              </label>
              <input
                id="followup-mcp"
                type="text"
                placeholder="e.g., benchmark deltas and unresolved failure modes"
                value={followUpQuestion}
                onChange={(e) => setFollowUpQuestion(e.target.value)}
                disabled={formDisabled}
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:bg-gray-100"
              />
            </div>

            {error && (
              <div className="p-3 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm">{error}</div>
            )}
          </div>

          {streamState === "streaming" && (
            <div className="space-y-4">
              <ResearchProgressIndicator progress={latestProgress} allProgress={progress} />
              <button
                onClick={handleCancel}
                className="w-full bg-red-600 text-white py-2 px-4 rounded-lg font-medium hover:bg-red-700 transition-colors"
              >
                Cancel
              </button>
            </div>
          )}

          {(streamState === "complete" || streamState === "error") && digest && (
            <div className="space-y-4">
              <button
                onClick={() => {
                  setStreamState("idle");
                  setDigest(null);
                  setProgress([]);
                  setConversationHistory([]);
                  setFollowUpQuestion("");
                  setConversationId(
                    typeof crypto !== "undefined" && "randomUUID" in crypto
                      ? crypto.randomUUID()
                      : `${Date.now()}-research-mcp`
                  );
                }}
                className="w-full bg-gray-600 text-white py-2 px-4 rounded-lg font-medium hover:bg-gray-700 transition-colors"
              >
                New MCP Research Conversation
              </button>

              <ResearchDigestResult digest={digest} />
            </div>
          )}
        </div>

        <div className="space-y-6">
          {renderHistoryCard()}
        </div>
      </div>
    </div>
  );
};

export default ResearchDigestMcpPanel;
