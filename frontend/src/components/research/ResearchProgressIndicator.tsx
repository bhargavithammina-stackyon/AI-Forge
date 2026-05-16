import React, { useMemo } from "react";
import { ResearchDigestProgress } from "../../types/research";

interface ResearchProgressIndicatorProps {
  progress: ResearchDigestProgress | undefined;
  allProgress: ResearchDigestProgress[];
}

const ResearchProgressIndicator: React.FC<ResearchProgressIndicatorProps> = ({
  progress,
  allProgress,
}) => {
  const stepDescriptions: Record<string, string> = {
    searching: "🔍 Searching arXiv",
    ranking: "📊 Ranking papers",
    evaluating: "✓ Evaluating evidence",
    generating: "✍️ Generating digest",
    complete: "✓ Complete!",
    error: "❌ Error",
  };

  const completedSteps = useMemo(() => {
    const seen = new Set<string>();
    const steps: string[] = [];
    for (const p of allProgress) {
      if (!seen.has(p.step)) {
        seen.add(p.step);
        steps.push(p.step);
      }
    }
    return steps;
  }, [allProgress]);

  return (
    <div className="bg-white rounded-lg shadow-md p-6 space-y-4 border border-gray-200">
      {/* Current Status */}
      {progress && (
        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <div className="text-lg font-semibold text-gray-900">
              {stepDescriptions[progress.step] || "Processing..."}
            </div>
            <div className="text-sm text-gray-600">
              Iteration {progress.current_iteration}
            </div>
          </div>

          <p className="text-gray-700 text-sm">{progress.status_message}</p>

          <div className="flex items-center justify-between text-sm">
            <span className="text-gray-600">Papers found: {progress.papers_found}</span>
          </div>

          {/* Progress Bar */}
          <div className="w-full bg-gray-200 rounded-full h-2">
            <div
              className="bg-blue-600 h-2 rounded-full transition-all duration-500"
              style={{
                width: `${(completedSteps.length / 4) * 100}%`,
              }}
            />
          </div>
        </div>
      )}

      {/* Step Timeline */}
      <div className="space-y-2">
        <div className="text-xs font-medium text-gray-600 uppercase">Progress</div>
        <div className="flex items-center space-x-2">
          {["searching", "ranking", "evaluating", "generating"].map((step, idx) => (
            <React.Fragment key={step}>
              {idx > 0 && (
                <div
                  className={`flex-1 h-1 rounded ${
                    completedSteps.includes(step) ? "bg-green-500" : "bg-gray-200"
                  }`}
                />
              )}
              <div
                className={`w-3 h-3 rounded-full transition-colors ${
                  completedSteps.includes(step)
                    ? "bg-green-500"
                    : progress?.step === step
                      ? "bg-blue-500"
                      : "bg-gray-300"
                }`}
                title={step}
              />
            </React.Fragment>
          ))}
        </div>
      </div>

      {/* Recent Updates */}
      {allProgress.length > 0 && (
        <div className="max-h-40 overflow-y-auto space-y-1">
          <div className="text-xs font-medium text-gray-600 uppercase">Recent Updates</div>
          <div className="space-y-1">
            {allProgress.slice(-3).map((p, idx) => (
              <div key={idx} className="text-xs text-gray-600 flex items-start space-x-2">
                <span className="text-gray-400 flex-shrink-0 mt-0.5">→</span>
                <span>{p.status_message}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export default ResearchProgressIndicator;
