import { useState } from "react";
import ReactMarkdown from "react-markdown";
import { createTask, getApiBase, listWorkspaceFiles } from "./api";
import "./App.css";

const DEFAULT_WORKSPACE =
  "/mnt/mac-project/workspace/sample_project";

const SAMPLE_TASK =
  "Analyze this FastAPI project and summarize its structure";

export default function App() {
  const [workspace, setWorkspace] = useState(DEFAULT_WORKSPACE);
  const [task, setTask] = useState(SAMPLE_TASK);
  const [loading, setLoading] = useState(false);
  const [listing, setListing] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const [files, setFiles] = useState(null);

  async function handleRun(event) {
    event.preventDefault();
    setError("");
    setResult(null);
    setLoading(true);

    try {
      const data = await createTask(task.trim(), workspace.trim());
      setResult(data);
    } catch (err) {
      setError(err.message || "Failed to run analysis");
    } finally {
      setLoading(false);
    }
  }

  async function handleListFiles() {
    setError("");
    setListing(true);
    try {
      const data = await listWorkspaceFiles(workspace.trim());
      setFiles(data);
    } catch (err) {
      setError(err.message || "Failed to list files");
      setFiles(null);
    } finally {
      setListing(false);
    }
  }

  return (
    <div className="page">
      <div className="glow" aria-hidden="true" />

      <header className="hero">
        <p className="brand">Folder Agent</p>
        <h1>Ask a question about any project folder.</h1>
        <p className="lede">
          The agent reads local files and can call OpenAI docs through MCPFS,
          then returns a summary and a saved report.
        </p>
      </header>

      <main className="layout">
        <form className="panel form" onSubmit={handleRun}>
          <label className="field">
            <span>Workspace path</span>
            <input
              value={workspace}
              onChange={(e) => setWorkspace(e.target.value)}
              placeholder="/mnt/mac-project/workspace/sample_project"
              required
            />
          </label>

          <label className="field">
            <span>Task</span>
            <textarea
              value={task}
              onChange={(e) => setTask(e.target.value)}
              rows={5}
              required
            />
          </label>

          <div className="actions">
            <button type="submit" className="primary" disabled={loading}>
              {loading ? "Running analysis…" : "Run analysis"}
            </button>
            <button
              type="button"
              className="ghost"
              onClick={handleListFiles}
              disabled={listing || loading}
            >
              {listing ? "Listing…" : "List files"}
            </button>
          </div>

          <p className="hint">
            API: <code>{getApiBase()}</code>
            {" · "}
            Analysis can take 1–2 minutes.
          </p>
        </form>

        <section className="panel results" aria-live="polite">
          {error ? <div className="error">{error}</div> : null}

          {!error && !result && !files ? (
            <div className="empty">
              <p>Results will show here after you run a task.</p>
            </div>
          ) : null}

          {result ? (
            <div className="stack">
              <div className="meta">
                <span className="pill">{result.status}</span>
                <span className="meta-id">task {result.task_id}</span>
              </div>

              <div>
                <h2>Answer</h2>
                <div className="answer">
                  <ReactMarkdown>{result.final_answer || ""}</ReactMarkdown>
                </div>
              </div>

              {result.report_path ? (
                <div>
                  <h2>Report</h2>
                  <p className="path">{result.report_path}</p>
                </div>
              ) : null}

              <div>
                <h2>Workspace</h2>
                <p className="path">{result.workspace}</p>
              </div>
            </div>
          ) : null}

          {files ? (
            <div className="stack files-block">
              <h2>Files in workspace</h2>
              <p className="path">{files.workspace}</p>
              <ul className="file-list">
                {(files.files || []).slice(0, 40).map((item) => (
                  <li key={item.path}>
                    <span className="file-type">{item.type}</span>
                    <span>{item.name}</span>
                  </li>
                ))}
              </ul>
              {(files.files || []).length > 40 ? (
                <p className="hint">Showing first 40 entries.</p>
              ) : null}
            </div>
          ) : null}
        </section>
      </main>
    </div>
  );
}
