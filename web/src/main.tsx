import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import type { FormEvent } from "react";
import "./style.css";
import { ReviewPanel } from "./ReviewPanel";
import { GitHubPanel } from "./GitHubPanel";
import { RuntimePanel } from "./RuntimePanel";
import { SourceLineagePanel } from "./SourceLineagePanel";

type Repository = { id: string; head_sha: string | null; state: string };
type Document = { path: string; git_object_id: string; sha256: string; text: string; start_line: number; end_line: number; interpretation: string; assumptions: { assumption_id: string; text: string; start_line: number; end_line: number }[] };
type Patch = { commit_sha: string; path: string; patch: string | null; sha256: string | null; exclusion_reason: string | null; temporal_eligibility: string; relation_label: null };
type Snapshot = { patches?: Patch[]; patch_inventory_truncated?: boolean; input_kind: string; repository_id: string; snapshot_sha: string; documents?: Document[]; files?: { path: string; exclusion_reason: string | null; git_object_id: string }[]; commits?: { sha: string; committer_time: string; subject: string }[]; review_state: string; aggregate_status: null; history_truncated?: boolean; coverage: string };
type Job = { id: string; kind: string; status: string; attempts: number; created_at: string; result: Snapshot | null; error: { code: string; message: string } | null };

function App() {
  const [key, setKey] = useState("");
  const [draft, setDraft] = useState("");
  const [repositories, setRepositories] = useState<Repository[]>([]);
  const [repositoryId, setRepositoryId] = useState("");
  const [jobs, setJobs] = useState<Job[]>([]);
  const [selected, setSelected] = useState<Job | null>(null);
  const [documentPath, setDocumentPath] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [view, setView] = useState<"repositories" | "runtime" | "github">("repositories");
  async function api<T>(path: string, token = key, init: RequestInit = {}): Promise<T> {
    const response = await fetch(`/api/v1${path}`, { ...init, headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json", ...init.headers } });
    if (!response.ok) {
      if (response.status === 401) throw new Error("The local API key was not accepted. Check your .env configuration.");
      const body = await response.json().catch(() => ({}));
      throw new Error(typeof body.detail === "string" ? body.detail : `Request failed (${response.status}).`);
    }
    return response.json();
  }
  async function refresh(token = key) {
    const [runs, sources] = await Promise.all([api<{ items: Job[] }>("/jobs?limit=100&kind=local_repository_import", token), api<{ items: Repository[] }>("/repositories", token)]);
    setJobs(runs.items.filter(j => j.kind === "local_repository_import"));
    setRepositories(sources.items);
    setRepositoryId(previous => previous || sources.items[0]?.id || "");
  }
  async function connect(event: FormEvent) {
    event.preventDefault(); setBusy(true); setError("");
    try { await refresh(draft); setKey(draft); setDraft(""); } catch (cause) { setError(message(cause)); } finally { setBusy(false); }
  }
  useEffect(() => {
    if (!key) return;
    let active = true;
    const timer = window.setInterval(async () => {
      try {
        const runs = await api<{ items: Job[] }>("/jobs?limit=100&kind=local_repository_import", key);
        if (!active) return;
        setJobs(runs.items.filter(j => j.kind === "local_repository_import"));
        if (selected && ["QUEUED", "RUNNING", "RETRY_WAIT"].includes(selected.status)) {
          const latest = await api<Job>(`/jobs/${selected.id}`, key);
          if (active) setSelected(latest);
        }
      } catch (cause) { if (active) setError(message(cause)); }
    }, 1500);
    return () => { active = false; clearInterval(timer); };
  }, [key, selected?.id, selected?.status]);
  async function importRepository() {
    setBusy(true); setError("");
    try {
      const sources = await api<{ items: Repository[] }>("/repositories");
      setRepositories(sources.items);
      const source = sources.items.find(r => r.id === repositoryId);
      if (!source?.head_sha) throw new Error("This repository is unavailable on the execution host.");
      setSelected(await api<Job>("/repository-imports", key, { method: "POST", body: JSON.stringify({ repository_id: source.id, snapshot_sha: source.head_sha }) }));
      setDocumentPath(""); await refresh();
    } catch (cause) { setError(message(cause)); } finally { setBusy(false); }
  }
  async function importCommit(sha: string, sourceId: string) {
    setBusy(true); setError("");
    try { setSelected(await api<Job>("/repository-imports", key, { method: "POST", body: JSON.stringify({ repository_id: sourceId, snapshot_sha: sha }) })); setDocumentPath(""); await refresh(); }
    catch (cause) { setError(message(cause)); } finally { setBusy(false); }
  }
  async function inspect(id: string) {
    setError("");
    try { setSelected(await api<Job>(`/jobs/${id}`)); setDocumentPath(""); } catch (cause) { setError(message(cause)); }
  }
  async function download() {
    if (!selected) return;
    try {
      const data = await api<Snapshot>(`/repository-imports/${selected.id}/export`);
      const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }));
      const link = window.document.createElement("a"); link.href = url; link.download = `repository-${data.snapshot_sha}.json`; link.click(); URL.revokeObjectURL(url);
    } catch (cause) { setError(message(cause)); }
  }
  const snapshot = selected?.result;
  const documents = snapshot?.documents || [];
  const document = documents.find(d => d.path === documentPath) || documents[0];
  const assumptions = documents.reduce((n, d) => n + d.assumptions.length, 0);
  const pending = jobs.filter(j => ["QUEUED", "RUNNING", "RETRY_WAIT"].includes(j.status)).length;
  return <div className="shell">
    <aside>
      <a className="brand" href="/" aria-label="DriftWatch home"><span className="brand-mark">D</span> DriftWatch</a>
      <div className="workspace"><span className="small-label">WORKSPACE</span><strong>Local workspace</strong><span className="workspace-note">Architecture evidence, in context.</span></div>
      <nav aria-label="Main navigation"><a href="#repositories" aria-current={view === "repositories" ? "page" : undefined} onClick={() => setView("repositories")}>Repositories</a><a href="#runtime" aria-current={view === "runtime" ? "page" : undefined} onClick={() => setView("runtime")}>Runtime assumptions</a><a href="#github" aria-current={view === "github" ? "page" : undefined} onClick={() => setView("github")}>GitHub sources</a></nav>
      <div className="sidebar-bottom"><span className="small-label">LOCAL GIT</span><p>Committed source evidence</p><span className="version">v0.1.0</span></div>
    </aside>
    <main id="repositories">
      <header><div>{view === "github" ? <><div className="eyebrow">WORKSPACE / GITHUB SOURCES</div><h1>Where do our decisions live?</h1><p>Connect repositories, find ADR files, and turn exact quotes into tracked assumptions.</p></> : view === "runtime" ? <><div className="eyebrow">WORKSPACE / RUNTIME ASSUMPTIONS</div><h1>Are our assumptions still true?</h1><p>Each approved check is evaluated against live metrics, with explicit uncertainty.</p></> : <><div className="eyebrow">WORKSPACE / REPOSITORIES</div><h1>Follow the evidence.</h1><p>Inspect actual committed decisions and their source history.</p></>}</div><span className={`connection ${key ? "online" : ""}`}>{key ? "Connected locally" : "Not connected"}</span></header>
      {view === "repositories" && <div className="notice"><span className="notice-label">REAL REPOSITORY DATA</span><p>Imports read a fixed Git commit from an approved local repository. Uncommitted files are excluded. Source imports do not establish an assumption status or measure application traffic.</p></div>}
      {error && <div className="error" role="alert">{error}</div>}
      {!key ? <section className="connect-panel"><div><div className="eyebrow">LOCAL ACCESS</div><h2>Open your workspace</h2><p>Enter <code>DRIFTWATCH_API_KEY</code> from your local <code>.env</code>. The key stays in this tab's memory and clears on disconnect.</p></div><form onSubmit={connect}><label htmlFor="api-key">Local API key</label><input id="api-key" type="password" autoComplete="off" value={draft} onChange={e => setDraft(e.target.value)} required/><button disabled={busy}>{busy ? "Connecting..." : "Connect workspace"}</button></form></section> : view === "github" ? <GitHubPanel apiKey={key}/> : view === "runtime" ? <RuntimePanel apiKey={key}/> : <>
        <div className="toolbar"><div><h2>Repository activity</h2><p>Real imports only. Each completed import retains its exact commit and source fingerprints.</p></div><div className="actions"><button className="secondary" onClick={() => { setKey(""); setDraft(""); setJobs([]); setRepositories([]); setSelected(null); setError(""); }}>Disconnect</button></div></div>
        <section className="repository-source"><label htmlFor="repository">Approved repository</label><select id="repository" value={repositoryId} onChange={e => setRepositoryId(e.target.value)}>{repositories.map(r => <option key={r.id} value={r.id}>{r.id} ({r.state.toLowerCase()})</option>)}</select><button onClick={importRepository} disabled={busy || !repositories.some(r => r.id === repositoryId && r.state === "AVAILABLE")}>{busy ? "Queuing..." : "Import committed repository"}</button>{repositories.length === 0 && <p>No repository has been allowlisted on this server.</p>}</section>
        <div className="stats"><div><span>REAL IMPORTS</span><strong>{jobs.length}</strong></div><div><span>COMPLETED</span><strong>{jobs.filter(j => j.status === "SUCCEEDED").length}</strong></div><div><span>PENDING / RETRY</span><strong>{pending}</strong></div></div>
        <div className="content-grid"><section className="run-list" aria-label="Repository imports"><div className="section-heading"><h3>Import history</h3><span>{jobs.length} imports</span></div>{jobs.length === 0 ? <div className="empty"><h3>No repository imported yet.</h3><p>Select an approved source and import its committed history.</p></div> : jobs.map(j => <button key={j.id} className={`run-row ${selected?.id === j.id ? "selected" : ""}`} onClick={() => inspect(j.id)}><div className="run-main"><strong>{j.result?.repository_id || "Repository import"}</strong><span>{new Date(j.created_at).toLocaleString()}</span></div><span className="status">{j.status}</span></button>)}</section>
        <section className="detail" aria-label="Selected repository import" data-job-id={selected?.id || ""}><div className="section-heading"><h3>Source snapshot</h3><span className="status">{selected?.status || "NO IMPORT SELECTED"}</span></div>{!selected ? <div className="empty"><p>Import or select a real repository snapshot.</p></div> : <>
          {selected.error && <div className="error" role="alert"><strong>{selected.error.code}</strong><p>{selected.error.message}</p></div>}
          {["QUEUED", "RUNNING", "RETRY_WAIT"].includes(selected.status) && <p role="status">The worker is reading the requested immutable Git objects. No assessment is implied.</p>}
          {snapshot && <><dl><div><dt>Repository</dt><dd>{snapshot.repository_id}</dd></div><div><dt>Exact snapshot commit</dt><dd><code>{snapshot.snapshot_sha}</code></dd></div><div><dt>Data source</dt><dd>{snapshot.input_kind}</dd></div><div><dt>Review state at import</dt><dd>{snapshot.review_state}</dd></div><div><dt>Files / decision documents / explicit candidates</dt><dd>{snapshot.files?.length || 0} / {documents.length} / {assumptions}</dd></div></dl>
          <p className="scope-note">{assumptions === 0 ? "No supported explicit assumption entries were found. Existing documents are retained verbatim; no assumptions or relation labels were invented." : "Extracted entries are candidates awaiting explicit human review."} Source interpretations and original review records are available below. Assessment checks below use a separate frozen review version; importing a snapshot alone gives no assumption verdict.</p>
          <button className="secondary" onClick={download}>Export real snapshot</button>
          <h3>Decision documents</h3>{documents.length > 0 ? <><label htmlFor="decision-document">Committed document</label><select id="decision-document" value={document?.path || ""} onChange={e => setDocumentPath(e.target.value)}>{documents.map(d => <option key={d.path} value={d.path}>{d.path}</option>)}</select>{document && <><dl><div><dt>Git blob</dt><dd><code>{document.git_object_id}</code></dd></div><div><dt>SHA-256</dt><dd><code>{document.sha256}</code></dd></div><div><dt>Source lines</dt><dd>{document.start_line}-{document.end_line}</dd></div></dl><pre className="source-text">{document.text}</pre></>}</> : <p>No eligible decision document at this revision.</p>}
          <SourceLineagePanel key={selected.id} apiKey={key} targetId={selected.id} imports={jobs.filter(j => j.status === "SUCCEEDED")} repositoryId={snapshot.repository_id}/>
          <h3>Actual commit history</h3><p>Committer timestamps are source metadata, not decision-adoption times.{snapshot.history_truncated ? " History is bounded to 100 commits." : ""}</p><ul>{snapshot.commits?.map(c => <li key={c.sha}><strong>{c.subject}</strong><br/><code>{c.sha}</code><br/>{c.committer_time}<br/><button className="secondary" disabled={busy} onClick={() => importCommit(c.sha, snapshot.repository_id)}>Import this commit</button></li>)}</ul>
          {document && <ReviewPanel key={selected.id + ":" + document.path} apiKey={key} jobId={selected.id} source={document} patches={snapshot.patches || []}/>}
          <h3>Committed patches awaiting review</h3><p>These changes have no relation label or established temporal eligibility. Relevance to a decision requires review.{snapshot.patch_inventory_truncated ? " Patch inventory reached its configured bound." : ""}</p>{snapshot.patches?.map(p => <details key={p.commit_sha + p.path}><summary>{p.path} | {p.commit_sha.slice(0, 12)}</summary><p>{p.exclusion_reason || "UNREVIEWED; temporal eligibility not evaluated"}</p>{p.sha256 && <p>Patch SHA-256: <code>{p.sha256}</code></p>}{p.patch && <pre className="source-text">{p.patch}</pre>}</details>)}
          <details><summary>File inventory and exclusions</summary><ul>{snapshot.files?.map(f => <li key={f.path}><code>{f.path}</code> ? {f.exclusion_reason || "INVENTORIED"}</li>)}</ul></details></>}
        </>}</section></div>
      </>}
      <footer><span>DriftWatch</span><span>Evidence first. Uncertainty explicit.</span></footer>
    </main>
  </div>;
}
function message(cause: unknown) { return cause instanceof Error ? cause.message : "Request failed."; }
createRoot(document.getElementById("root")!).render(<App/>);
