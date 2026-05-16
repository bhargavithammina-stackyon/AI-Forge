import { FormEvent, useEffect, useMemo, useState } from "react";

import { getDataFrameConfig, queryDataFrameFromFile, queryDataFrameFromGoogleSheet } from "../../lib/apiClient";
import { getAccessToken } from "../../lib/auth";
import { DataFrameQueryResponse } from "../../types/dataframeAgent";

type SourceMode = "file" | "sheet";

export function DataFrameAgentPanel() {
  const [sourceMode, setSourceMode] = useState<SourceMode>("file");
  const [file, setFile] = useState<File | null>(null);
  const [sheetUrl, setSheetUrl] = useState("");
  const [worksheet, setWorksheet] = useState("");
  const [cellRange, setCellRange] = useState("");
  const [question, setQuestion] = useState("");
  const [maxPreviewRows, setMaxPreviewRows] = useState(20);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [response, setResponse] = useState<DataFrameQueryResponse | null>(null);
  const [serviceAccountEmail, setServiceAccountEmail] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    const token = getAccessToken();
    if (!token) return;
    getDataFrameConfig(token)
      .then((cfg) => setServiceAccountEmail(cfg.service_account_email))
      .catch(() => undefined);
  }, []);

  const handleCopyEmail = () => {
    if (!serviceAccountEmail) return;
    void navigator.clipboard.writeText(serviceAccountEmail);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const canSubmit = useMemo(() => {
    if (loading || !question.trim()) return false;
    if (sourceMode === "file") return !!file;
    return sheetUrl.trim().length > 0;
  }, [loading, question, sourceMode, file, sheetUrl]);

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    const token = getAccessToken();
    if (!token) {
      setError("Session not found. Please log in again.");
      return;
    }

    setLoading(true);
    setError("");
    setResponse(null);

    try {
      if (sourceMode === "file") {
        if (!file) {
          throw new Error("Please choose a CSV or XLSX file");
        }

        const result = await queryDataFrameFromFile(token, {
          file,
          question: question.trim(),
          maxPreviewRows,
        });
        setResponse(result);
      } else {
        const result = await queryDataFrameFromGoogleSheet(token, {
          sheet_url: sheetUrl.trim(),
          worksheet: worksheet.trim() || null,
          cell_range: cellRange.trim() || null,
          question: question.trim(),
          max_preview_rows: maxPreviewRows,
        });
        setResponse(result);
      }
    } catch (err) {
      const message = err instanceof Error ? err.message : "Failed to run dataframe agent query";
      setError(message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="grid min-h-[calc(100vh-160px)] grid-cols-1 gap-4 p-4 sm:p-5 lg:grid-cols-[360px_1fr]">
      <section className="flex flex-col overflow-y-auto rounded-2xl border border-forest-900/10 bg-white/[0.78] p-4 shadow-sm backdrop-blur-sm">
        <h2 className="text-xl font-bold text-forest-900">CSV / Google Sheets Query Agent</h2>
        <p className="mt-1 text-xs text-forest-800/75">
          Load a CSV, XLSX, or Google Sheet and ask natural-language questions with a Pandas agent.
        </p>

        <div className="mt-4 inline-flex w-fit rounded-full border border-forest-900/10 bg-white p-1">
          <button
            type="button"
            className={`rounded-full px-3 py-1.5 text-xs font-semibold ${
              sourceMode === "file" ? "bg-forest-700 text-white" : "text-forest-800"
            }`}
            onClick={() => setSourceMode("file")}
          >
            File
          </button>
          <button
            type="button"
            className={`rounded-full px-3 py-1.5 text-xs font-semibold ${
              sourceMode === "sheet" ? "bg-forest-700 text-white" : "text-forest-800"
            }`}
            onClick={() => setSourceMode("sheet")}
          >
            Google Sheet
          </button>
        </div>

        {sourceMode === "sheet" && serviceAccountEmail && (
          <div className="mt-3 rounded-xl border border-blue-200 bg-blue-50 px-3 py-2.5 text-xs text-blue-900">
            <div className="font-semibold">Before running — share the sheet:</div>
            <div className="mt-1 break-all">{serviceAccountEmail}</div>
            <button
              type="button"
              onClick={handleCopyEmail}
              className="mt-1.5 rounded-lg border border-blue-300 bg-white px-2.5 py-1 text-xs font-semibold text-blue-700 hover:bg-blue-50"
            >
              {copied ? "Copied!" : "Copy email"}
            </button>
            <div className="mt-1 text-blue-700">Open the Google Sheet &rarr; Share &rarr; paste email &rarr; grant Viewer access.</div>
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-4 space-y-3">
          {sourceMode === "file" ? (
            <div>
              <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-600">
                Upload CSV/XLSX
              </label>
              <input
                type="file"
                accept=".csv,.xlsx"
                className="w-full rounded-xl border border-forest-900/20 bg-white px-3 py-2 text-sm"
                onChange={(e) => setFile(e.target.files?.[0] || null)}
              />
              {file && <p className="mt-1 text-xs text-slate-600">Selected: {file.name}</p>}
            </div>
          ) : (
            <>
              <div>
                <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-600">Google Sheet URL or ID</label>
                <input
                  className="w-full rounded-xl border border-forest-900/20 bg-white px-3 py-2 text-sm"
                  placeholder="https://docs.google.com/spreadsheets/d/..."
                  value={sheetUrl}
                  onChange={(e) => setSheetUrl(e.target.value)}
                />
              </div>
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                <input
                  className="rounded-xl border border-forest-900/20 bg-white px-3 py-2 text-sm"
                  placeholder="Worksheet (optional)"
                  value={worksheet}
                  onChange={(e) => setWorksheet(e.target.value)}
                />
                <input
                  className="rounded-xl border border-forest-900/20 bg-white px-3 py-2 text-sm"
                  placeholder="Range (optional), e.g. A1:F500"
                  value={cellRange}
                  onChange={(e) => setCellRange(e.target.value)}
                />
              </div>
            </>
          )}

          <div>
            <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-600">Question</label>
            <textarea
              className="w-full rounded-xl border border-forest-900/20 bg-white px-3 py-2.5 text-sm leading-relaxed"
              rows={4}
              placeholder="Example: What is the average monthly revenue by region?"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-semibold uppercase tracking-wide text-slate-600">Preview Rows</label>
            <input
              type="number"
              min={1}
              max={200}
              value={maxPreviewRows}
              onChange={(e) => setMaxPreviewRows(Math.min(200, Math.max(1, Number(e.target.value) || 20)))}
              className="w-28 rounded-xl border border-forest-900/20 bg-white px-3 py-2 text-sm"
            />
          </div>

          <button
            type="submit"
            disabled={!canSubmit}
            className="rounded-xl bg-gradient-to-r from-forest-500 to-forest-700 px-4 py-2 text-sm font-semibold text-white transition hover:brightness-105 disabled:opacity-60"
          >
            {loading ? "Analyzing..." : "Run DataFrame Agent"}
          </button>
        </form>

        {error && <div className="mt-3 rounded-xl border border-red-300 bg-red-50 px-3 py-2 text-sm text-red-700">{error}</div>}
      </section>

      <section className="flex min-w-0 flex-col overflow-y-auto rounded-2xl border border-forest-900/10 bg-white/[0.78] p-4 shadow-sm backdrop-blur-sm">
        <h3 className="text-xl font-bold text-forest-900">Result</h3>

        {!response && !loading && (
          <div className="mt-4 rounded-xl border border-dashed border-forest-900/20 bg-white/70 p-4 text-sm text-forest-800/80">
            Submit a question to see answer, generated Python steps, and data preview.
          </div>
        )}

        {loading && (
          <div className="mt-4 rounded-xl border border-forest-900/10 bg-white/80 p-4 text-sm text-forest-800">
            Running LangChain Pandas agent...
          </div>
        )}

        {response && (
          <div className="mt-4 space-y-3">
            <div className="rounded-xl border border-slate-200 bg-white p-3 text-sm text-slate-800">
              <div className="text-xs font-semibold uppercase tracking-wide text-slate-600">Answer</div>
              <div className="mt-1 whitespace-pre-wrap break-words">{response.answer}</div>
            </div>

            <div className="grid grid-cols-1 gap-2 text-xs text-slate-700 sm:grid-cols-2 lg:grid-cols-4">
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-2">Model: {response.model}</div>
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-2">Source: {response.source_name}</div>
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-2">Rows: {response.dataframe_rows}</div>
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-2">Columns: {response.dataframe_columns}</div>
            </div>

            <div>
              <div className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-600">Generated Python Steps</div>
              <pre className="max-h-48 overflow-auto rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs whitespace-pre-wrap">
                {response.generated_python_steps.length > 0
                  ? response.generated_python_steps.join("\n\n")
                  : "No explicit Python steps returned."}
              </pre>
            </div>

            <div>
              <div className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-600">Preview Rows</div>
              <div className="max-h-80 overflow-auto rounded-xl border border-slate-200 bg-white">
                <table className="min-w-full border-collapse text-xs">
                  <thead>
                    <tr className="bg-slate-50">
                      {response.columns.map((column) => (
                        <th key={column} className="border-b border-slate-200 px-3 py-2 text-left font-semibold text-slate-700">
                          {column}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {response.preview_rows.map((row, rowIndex) => (
                      <tr key={`preview-${rowIndex}`} className="odd:bg-white even:bg-slate-50/50">
                        {response.columns.map((column) => (
                          <td key={`${rowIndex}-${column}`} className="border-b border-slate-100 px-3 py-2 align-top text-slate-800">
                            {String(row[column] ?? "")}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
