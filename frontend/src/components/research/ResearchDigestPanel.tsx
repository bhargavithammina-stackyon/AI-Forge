import React, { useState, useRef } from "react";
import { generateResearchDigestStream } from "../../lib/apiClient";
import { getAccessToken } from "../../lib/auth";
import {
  ResearchDigest,
  ResearchDigestProgress,
  ResearchDigestRequest,
} from "../../types/research";
import ResearchDigestResult from "./ResearchDigestResult";
import ResearchProgressIndicator from "./ResearchProgressIndicator";

type StreamState = "idle" | "streaming" | "complete" | "error";

const ResearchDigestPanel: React.FC = () => {
  const [topic, setTopic] = useState("");
  const [followUpQuestion, setFollowUpQuestion] = useState("");
  const [conversationHistory, setConversationHistory] = useState<string[]>([]);
  const [conversationId, setConversationId] = useState(() =>
    typeof crypto !== "undefined" && "randomUUID" in crypto
      ? crypto.randomUUID()
      : `${Date.now()}-research`
  );
  const [maxIterations, setMaxIterations] = useState(3);
  const [minEvidencePapers, setMinEvidencePapers] = useState(5);
  const [streamState, setStreamState] = useState<StreamState>("idle");
  const [progress, setProgress] = useState<ResearchDigestProgress[]>([]);
  const [digest, setDigest] = useState<ResearchDigest | null>(null);
  const [error, setError] = useState<string | null>(null);
  const abortControllerRef = useRef<AbortController | null>(null);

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

      const result = await generateResearchDigestStream(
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
      console.error("Research digest generation failed:", err);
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

  return (
    <div className="w-full max-w-6xl mx-auto p-6 space-y-6">
      {/* Header */}
      <div className="space-y-2">
        <h1 className="text-3xl font-bold text-gray-900">Research Digest Agent</h1>
        <p className="text-gray-600">
          Autonomously search arXiv and generate structured research digests
        </p>
      </div>

      {/* Input Form */}
      {streamState === "idle" && (
        <div className="bg-white rounded-lg shadow-md p-6 space-y-4 border border-gray-200">
          <div className="space-y-2">
            <label htmlFor="topic" className="block text-sm font-medium text-gray-700">
              Research Topic
            </label>
            <input
              id="topic"
              type="text"
              placeholder="e.g., Quantum error correction, Machine learning transformers, Climate change mitigation..."
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              onKeyPress={(e) => e.key === "Enter" && handleGenerateDigest()}
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <label htmlFor="maxIter" className="block text-sm font-medium text-gray-700">
                Max Iterations
              </label>
              <input
                id="maxIter"
                type="number"
                min="1"
                max="10"
                value={maxIterations}
                onChange={(e) => setMaxIterations(Math.max(1, parseInt(e.target.value) || 1))}
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>

            <div className="space-y-2">
              <label htmlFor="minPapers" className="block text-sm font-medium text-gray-700">
                Min Evidence Papers
              </label>
              <input
                id="minPapers"
                type="number"
                min="1"
                max="50"
                value={minEvidencePapers}
                onChange={(e) => setMinEvidencePapers(Math.max(1, parseInt(e.target.value) || 1))}
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
          </div>

          <button
            onClick={handleGenerateDigest}
            disabled={!topic.trim()}
            className="w-full bg-blue-600 text-white py-2 px-4 rounded-lg font-medium hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
          >
            Generate Research Digest
          </button>

          <div className="space-y-2">
            <label htmlFor="followup" className="block text-sm font-medium text-gray-700">
              Follow-up Focus (Optional)
            </label>
            <input
              id="followup"
              type="text"
              placeholder="e.g., compare SOTA benchmarks and common limitations"
              value={followUpQuestion}
              onChange={(e) => setFollowUpQuestion(e.target.value)}
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          {error && (
            <div className="p-3 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm">
              {error}
            </div>
          )}
        </div>
      )}

      {/* Streaming Progress */}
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

      {/* Results */}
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
                  : `${Date.now()}-research`
              );
            }}
            className="w-full bg-gray-600 text-white py-2 px-4 rounded-lg font-medium hover:bg-gray-700 transition-colors"
          >
            New Research Conversation
          </button>

          <div className="bg-white border border-gray-200 rounded-lg p-4 space-y-3">
            <label htmlFor="followup-complete" className="block text-sm font-medium text-gray-700">
              Ask Follow-up Question
            </label>
            <input
              id="followup-complete"
              type="text"
              placeholder="e.g., What are the top unresolved limitations?"
              value={followUpQuestion}
              onChange={(e) => setFollowUpQuestion(e.target.value)}
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
            <button
              onClick={handleGenerateDigest}
              disabled={!topic.trim() || !followUpQuestion.trim()}
              className="w-full bg-indigo-600 text-white py-2 px-4 rounded-lg font-medium hover:bg-indigo-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
            >
              Generate Follow-up Digest
            </button>
          </div>

          <ResearchDigestResult digest={digest} />
        </div>
      )}

      {/* Error Display */}
      {streamState === "error" && !digest && error && (
        <div className="p-4 bg-red-50 border border-red-200 rounded-lg space-y-3">
          <div className="text-red-700 font-medium">Error</div>
          <div className="text-red-600 text-sm">{error}</div>
          <button
            onClick={() => setStreamState("idle")}
            className="w-full bg-red-600 text-white py-2 px-4 rounded-lg font-medium hover:bg-red-700 transition-colors"
          >
            Try Again
          </button>
        </div>
      )}
    </div>
  );
};

export default ResearchDigestPanel;
