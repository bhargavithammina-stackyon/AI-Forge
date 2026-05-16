import { FormEvent, useEffect, useMemo, useState } from "react";

import {
  askSqlQuestion,
  askSqlQuestionStream,
  createSqlConnection,
  deleteSqlConnection,
  listSqlConnections,
} from "../../lib/apiClient";
import { getAccessToken } from "../../lib/auth";
import {
  SQLAskResponse,
  SQLConnection,
  SQLConnectionCreateRequest,
} from "../../types/sqlAssistant";

const EMPTY_CONNECTION_FORM: SQLConnectionCreateRequest = {
  name: "",
  host: "",
  port: 5432,
  username: "",
  password: "",
  database_name: "",
  ssl_mode: "require",
};

export function SqlAssistantPanel() {
  const [connections, setConnections] = useState<SQLConnection[]>([]);
  const [selectedConnectionId, setSelectedConnectionId] = useState("");
  const [question, setQuestion] = useState("");
  const [creatingConnection, setCreatingConnection] = useState(false);
  const [asking, setAsking] = useState(false);
  const [error, setError] = useState("");
  const [streamedAnswer, setStreamedAnswer] = useState("");
  const [response, setResponse] = useState<SQLAskResponse | null>(null);
  const [form, setForm] = useState<SQLConnectionCreateRequest>(EMPTY_CONNECTION_FORM);
  const [showConnectionForm, setShowConnectionForm] = useState(true);

  const canAsk = useMemo(
    () => !!selectedConnectionId && question.trim().length > 0 && !asking,
    [selectedConnectionId, question, asking],
  );

  const loadConnections = async () => {
    const token = getAccessToken();
    if (!token) return;
    const rows = await listSqlConnections(token);
    setConnections(rows);
    if (!selectedConnectionId && rows.length > 0) {
      setSelectedConnectionId(rows[0].id);
      setShowConnectionForm(false);
    }
  };

  useEffect(() => {
    void loadConnections();
  }, []);

  const handleCreateConnection = async (event: FormEvent) => {
    event.preventDefault();
    const token = getAccessToken();
    if (!token) {
      setError("Session not found. Please log in again.");
      return;
    }

    setCreatingConnection(true);
    setError("");
    try {
      const created = await createSqlConnection(token, form);
      setConnections((prev) => [created, ...prev]);
      setSelectedConnectionId(created.id);
      setForm(EMPTY_CONNECTION_FORM);
      setShowConnectionForm(false);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Failed to create SQL connection";
      setError(message);
    } finally {
      setCreatingConnection(false);
    }
  };

  const handleDeleteConnection = async (connectionId: string) => {
    const token = getAccessToken();
    if (!token) {
      setError("Session not found. Please log in again.");
      return;
    }

    setError("");
    try {
      await deleteSqlConnection(token, connectionId);
      const updated = connections.filter((conn) => conn.id !== connectionId);
      setConnections(updated);
      if (selectedConnectionId === connectionId) {
        setSelectedConnectionId(updated[0]?.id || "");
      }
    } catch (err) {
      const message = err instanceof Error ? err.message : "Failed to delete SQL connection";
      setError(message);
    }
  };

  const handleAsk = async (event: FormEvent) => {
    event.preventDefault();
    const token = getAccessToken();
    if (!token) {
      setError("Session not found. Please log in again.");
      return;
    }

    setAsking(true);
    setError("");
    setResponse(null);
    setStreamedAnswer("");

    try {
      const payload = {
        connection_id: selectedConnectionId,
        question: question.trim(),
        max_rows: 100,
      };

      const result = await askSqlQuestionStream(token, payload, (delta) => {
        setStreamedAnswer((prev) => prev + delta);
      });
      setResponse(result);
    } catch (_streamErr) {
      try {
        const payload = {
          connection_id: selectedConnectionId,
          question: question.trim(),
          max_rows: 100,
        };
        const result = await askSqlQuestion(token, payload);
        setResponse(result);
        setStreamedAnswer(result.answer || "");
      } catch (err) {
        const message = err instanceof Error ? err.message : "Failed to run SQL assistant query";
        setError(message);
      }
    } finally {
      setAsking(false);
    }
  };

  return (
    <div className="grid min-h-[calc(100vh-160px)] grid-cols-1 gap-4 p-4 sm:p-5 lg:grid-cols-[340px_1fr]">
      <section className="flex flex-col overflow-y-auto rounded-2xl border border-forest-900/10 bg-white/[0.78] p-4 shadow-sm backdrop-blur-sm">
        <div className="mb-3 flex items-center justify-between">
          <div>
            <h2 className="text-xl font-bold text-forest-900">Database Connections</h2>
            <p className="text-xs text-forest-800/75">Store and reuse approved data sources for demos.</p>
          </div>
          <button
            type="button"
            onClick={() => setShowConnectionForm((v) => !v)}
            className="rounded-lg border border-forest-600/40 bg-forest-50 px-3 py-1.5 text-xs font-semibold text-forest-700 transition hover:bg-forest-100"
          >
            {showConnectionForm ? "Cancel" : "+ Add"}
          </button>
        </div>

        {showConnectionForm && <form onSubmit={handleCreateConnection} className="grid gap-2.5">
          <input
            className="rounded-xl border border-forest-900/20 bg-white px-3 py-2 text-sm"
            placeholder="Connection name"
            value={form.name}
            onChange={(e) => setForm((prev) => ({ ...prev, name: e.target.value }))}
            required
          />
          <input
            className="rounded-xl border border-forest-900/20 bg-white px-3 py-2 text-sm"
            placeholder="Host"
            value={form.host}
            onChange={(e) => setForm((prev) => ({ ...prev, host: e.target.value }))}
            required
          />
          <div className="grid grid-cols-2 gap-2">
            <input
              className="rounded-xl border border-forest-900/20 bg-white px-3 py-2 text-sm"
              type="number"
              min={1}
              max={65535}
              placeholder="Port"
              value={form.port}
              onChange={(e) => setForm((prev) => ({ ...prev, port: Number(e.target.value) || 5432 }))}
              required
            />
            <select
              className="rounded-xl border border-forest-900/20 bg-white px-3 py-2 text-sm"
              value={form.ssl_mode || "prefer"}
              onChange={(e) =>
                setForm((prev) => ({
                  ...prev,
                  ssl_mode: e.target.value as SQLConnectionCreateRequest["ssl_mode"],
                }))
              }
            >
              <option value="disable">disable</option>
              <option value="allow">allow</option>
              <option value="prefer">prefer</option>
              <option value="require">require</option>
              <option value="verify-ca">verify-ca</option>
              <option value="verify-full">verify-full</option>
            </select>
          </div>
          <input
            className="rounded-xl border border-forest-900/20 bg-white px-3 py-2 text-sm"
            placeholder="Username"
            value={form.username}
            onChange={(e) => setForm((prev) => ({ ...prev, username: e.target.value }))}
            required
          />
          <input
            className="rounded-xl border border-forest-900/20 bg-white px-3 py-2 text-sm"
            type="password"
            placeholder="Password"
            value={form.password}
            onChange={(e) => setForm((prev) => ({ ...prev, password: e.target.value }))}
            required
          />
          <input
            className="rounded-xl border border-forest-900/20 bg-white px-3 py-2 text-sm"
            placeholder="Database name"
            value={form.database_name}
            onChange={(e) => setForm((prev) => ({ ...prev, database_name: e.target.value }))}
            required
          />

          <button
            type="submit"
            disabled={creatingConnection}
            className="rounded-xl bg-gradient-to-r from-forest-600 to-forest-700 px-3 py-2 text-sm font-semibold text-white transition hover:brightness-105 disabled:opacity-60"
          >
            {creatingConnection ? "Saving..." : "Save Connection"}
          </button>
        </form>}

        <div className="mt-4 space-y-2">
          {connections.map((conn) => (
            <div
              key={conn.id}
              className={`rounded-xl border p-2.5 text-sm transition ${
                selectedConnectionId === conn.id ? "border-forest-500 bg-forest-50" : "border-forest-900/10 bg-white"
              }`}
            >
              <button type="button" className="w-full text-left" onClick={() => setSelectedConnectionId(conn.id)}>
                <div className="font-semibold text-forest-900">{conn.name}</div>
                <div className="text-xs text-slate-600">
                  {conn.host}:{conn.port} / {conn.database_name}
                </div>
              </button>
              <button
                type="button"
                className="mt-2 text-xs font-medium text-red-700"
                onClick={() => void handleDeleteConnection(conn.id)}
              >
                Delete
              </button>
            </div>
          ))}
        </div>
      </section>

      <section className="flex min-w-0 flex-col overflow-y-auto rounded-2xl border border-forest-900/10 bg-white/[0.78] p-4 shadow-sm backdrop-blur-sm">
        <h2 className="mb-1 text-xl font-bold text-forest-900">Ask Questions in Natural Language</h2>
        <p className="mb-4 text-xs text-forest-800/75">Use business language and let the assistant generate safe SQL.</p>

        <form onSubmit={handleAsk} className="space-y-3">
          <textarea
            className="w-full rounded-xl border border-forest-900/20 bg-white px-3 py-2.5 text-sm leading-relaxed focus:outline-none focus:ring-2 focus:ring-forest-400/40"
            rows={4}
            placeholder="Example: Compare weekly ticket volume by support team"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
          />
          <button
            type="submit"
            disabled={!canAsk}
            className="rounded-xl bg-gradient-to-r from-forest-500 to-forest-700 px-4 py-2 text-sm font-semibold text-white transition hover:brightness-105 disabled:opacity-60"
          >
            {asking ? "Querying..." : "Run Query"}
          </button>
        </form>

        {error && <div className="mt-3 rounded-xl border border-red-300 bg-red-50 px-3 py-2 text-sm text-red-700">{error}</div>}

        {(streamedAnswer || response) && (
          <div className="mt-4 space-y-3">
            <div>
              <div className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-600">Generated SQL</div>
              <pre className="max-h-48 overflow-auto rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs leading-relaxed text-slate-800 whitespace-pre-wrap">
                {response?.generated_sql || "Generating SQL..."}
              </pre>
            </div>

            <div>
              <div className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-600">Answer</div>
              <div className="rounded-xl border border-slate-200 bg-white p-3 text-sm text-slate-800 break-words whitespace-pre-wrap">{streamedAnswer || "..."}</div>
            </div>

            {response?.result && (
              <div>
                <div className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-600">
                  Results ({response.result.row_count} rows)
                </div>
                <div className="max-h-72 overflow-auto rounded-xl border border-slate-200 bg-white">
                  <table className="min-w-full border-collapse text-xs">
                    <thead>
                      <tr className="bg-slate-50">
                        {response.result.columns.map((column) => (
                          <th key={column} className="border-b border-slate-200 px-3 py-2 text-left font-semibold text-slate-700">
                            {column}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {response.result.rows.map((row, rowIndex) => (
                        <tr key={`row-${rowIndex}`} className="odd:bg-white even:bg-slate-50/50">
                          {response.result.columns.map((column) => (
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
            )}
          </div>
        )}
      </section>
    </div>
  );
}
