import React, { useState } from "react";
import { ResearchDigest } from "../../types/research";

interface ResearchDigestResultProps {
  digest: ResearchDigest;
}

const ResearchDigestResult: React.FC<ResearchDigestResultProps> = ({ digest }) => {
  const [expandedSections, setExpandedSections] = useState<Record<string, boolean>>({
    overview: true,
    findings: true,
    papers: true,
    technical: true,
    trends: true,
    limitations: true,
    future: true,
    summary: true,
  });

  const toggleSection = (section: string) => {
    setExpandedSections((prev) => ({
      ...prev,
      [section]: !prev[section],
    }));
  };

  const SectionHeader: React.FC<{ title: string; section: string; count?: number }> = ({
    title,
    section,
    count,
  }) => (
    <button
      onClick={() => toggleSection(section)}
      className="w-full flex items-center justify-between p-3 bg-gradient-to-r from-blue-50 to-indigo-50 hover:from-blue-100 hover:to-indigo-100 rounded-lg transition-colors border border-blue-200 text-left"
    >
      <div className="flex items-center space-x-2">
        <span className="font-semibold text-gray-900">{title}</span>
        {count !== undefined && (
          <span className="px-2 py-1 text-xs bg-blue-200 text-blue-700 rounded-full">
            {count}
          </span>
        )}
      </div>
      <span className="text-gray-600">
        {expandedSections[section] ? "▼" : "▶"}
      </span>
    </button>
  );

  return (
    <div className="space-y-6 bg-white rounded-lg shadow-md p-6 border border-gray-200">
      {/* Header */}
      <div className="space-y-2 border-b pb-4">
        <h2 className="text-2xl font-bold text-gray-900">{digest.title}</h2>
        <p className="text-gray-700">{digest.topic_overview || digest.summary}</p>
        <div className="flex items-center space-x-4 text-sm text-gray-600 pt-2">
          <span>📄 {digest.papers_analyzed} papers analyzed</span>
          <span>🔄 {digest.search_iterations} search iterations</span>
        </div>
      </div>

      {/* Topic Overview */}
      <div className="space-y-3">
        <SectionHeader title="Topic Overview" section="overview" />
        {expandedSections.overview && (
          <p className="text-sm text-gray-700 pl-2">{digest.topic_overview || digest.summary}</p>
        )}
      </div>

      {/* Key Findings */}
      <div className="space-y-3">
        <SectionHeader
          title="Key Findings"
          section="findings"
          count={digest.key_findings.length}
        />
        {expandedSections.findings && digest.key_findings.length > 0 && (
          <ul className="space-y-2 pl-2">
            {digest.key_findings.map((finding, idx) => (
              <li
                key={idx}
                className="flex items-start space-x-3 text-gray-700 text-sm"
              >
                <span className="text-blue-600 font-bold flex-shrink-0 mt-0.5">
                  {idx + 1}.
                </span>
                <span>{finding}</span>
              </li>
            ))}
          </ul>
        )}
      </div>

      {/* Important Papers */}
      <div className="space-y-3">
        <SectionHeader
          title="Important Papers"
          section="papers"
          count={digest.important_papers.length}
        />
        {expandedSections.papers && digest.important_papers.length > 0 && (
          <div className="space-y-3 pl-2">
            {digest.important_papers.map((paper, idx) => (
              <div
                key={idx}
                className="p-3 border border-gray-200 rounded-lg hover:border-blue-400 hover:shadow-sm transition-all"
              >
                <a
                  href={paper.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-blue-600 hover:text-blue-800 font-medium block truncate"
                  title={paper.title}
                >
                  {paper.title}
                </a>
                <div className="flex items-center space-x-2 mt-1 text-xs text-gray-600">
                  <span>
                    {paper.authors.slice(0, 2).join(", ")}
                    {paper.authors.length > 2 ? " et al." : ""}
                  </span>
                  <span>•</span>
                  <span>{paper.published_date.split("T")[0]}</span>
                  <span>•</span>
                  <span className="text-blue-600 font-medium">
                    {(paper.relevance_score * 100).toFixed(0)}% relevant
                  </span>
                </div>
                <p className="mt-2 text-sm text-gray-600 line-clamp-2">
                  {paper.summary}
                </p>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Trends */}
      <div className="space-y-3">
        <SectionHeader title="Research Trends" section="trends" count={digest.trends.length} />
        {expandedSections.trends && digest.trends.length > 0 && (
          <ul className="space-y-2 pl-2">
            {digest.trends.map((trend, idx) => (
              <li
                key={idx}
                className="flex items-start space-x-3 text-gray-700 text-sm"
              >
                <span className="text-green-600 font-bold flex-shrink-0 mt-0.5">
                  📈
                </span>
                <span>{trend}</span>
              </li>
            ))}
          </ul>
        )}
      </div>

      {/* Technical Insights */}
      <div className="space-y-3">
        <SectionHeader
          title="Technical Insights"
          section="technical"
          count={(digest.technical_insights || []).length}
        />
        {expandedSections.technical && (digest.technical_insights || []).length > 0 && (
          <ul className="space-y-2 pl-2">
            {(digest.technical_insights || []).map((insight, idx) => (
              <li
                key={idx}
                className="flex items-start space-x-3 text-gray-700 text-sm"
              >
                <span className="text-indigo-600 font-bold flex-shrink-0 mt-0.5">⚙</span>
                <span>{insight}</span>
              </li>
            ))}
          </ul>
        )}
      </div>

      {/* Limitations */}
      <div className="space-y-3">
        <SectionHeader
          title="Limitations"
          section="limitations"
          count={(digest.limitations || digest.open_problems || []).length}
        />
        {expandedSections.limitations && (digest.limitations || digest.open_problems || []).length > 0 && (
          <ul className="space-y-2 pl-2">
            {(digest.limitations || digest.open_problems || []).map((problem, idx) => (
              <li
                key={idx}
                className="flex items-start space-x-3 text-gray-700 text-sm"
              >
                <span className="text-yellow-600 font-bold flex-shrink-0 mt-0.5">
                  ?
                </span>
                <span>{problem}</span>
              </li>
            ))}
          </ul>
        )}
      </div>

      {/* Future Scope */}
      <div className="space-y-3">
        <SectionHeader
          title="Future Scope"
          section="future"
          count={(digest.future_scope || []).length}
        />
        {expandedSections.future && (digest.future_scope || []).length > 0 && (
          <ul className="space-y-2 pl-2">
            {(digest.future_scope || []).map((item, idx) => (
              <li
                key={idx}
                className="flex items-start space-x-3 text-gray-700 text-sm"
              >
                <span className="text-emerald-700 font-bold flex-shrink-0 mt-0.5">→</span>
                <span>{item}</span>
              </li>
            ))}
          </ul>
        )}
      </div>

      {/* Final Summary */}
      <div className="space-y-3">
        <SectionHeader title="Final Summary" section="summary" />
        {expandedSections.summary && (
          <p className="text-sm text-gray-700 pl-2">
            {digest.final_summary || digest.topic_overview || digest.summary}
          </p>
        )}
      </div>

      {/* References */}
      {digest.references.length > 0 && (
        <div className="space-y-3 border-t pt-4">
          <div className="text-sm font-semibold text-gray-900">
            Key References ({digest.references.length})
          </div>
          <ul className="space-y-1 pl-4 list-disc text-sm text-gray-700">
            {digest.references.map((ref, idx) => (
              <li key={idx} className="text-gray-600">
                {ref}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Metadata */}
      <div className="border-t pt-4 flex justify-between text-xs text-gray-500">
        <span>Generated at {new Date().toLocaleString()}</span>
        <span>Research Agent v1.0</span>
      </div>
    </div>
  );
};

export default ResearchDigestResult;
