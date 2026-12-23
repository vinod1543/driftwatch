// Research tools (advanced): local Git snapshot imports and source review used
// for the paper's evaluation. Kept out of the main menu; reached from Settings.
import { useEffect, useState } from "react";
import { api, errorText, post } from "./api";
import { ReviewPanel } from "./ReviewPanel";
import { SourceLineagePanel } from "./SourceLineagePanel";
import { ErrorBox, PageHead } from "./ui";

type Repository = { id: string; head_sha: string | null; state: string };
type Doc = { path: string; git_object_id: string; sha256: string; text: string; start_line: number; end_line: number; interpretation: string; assumptions: { assumption_id: string; text: string; start_line: number; end_line: number }[] };
type Patch = { commit_sha: string; path: string; patch: string | null; sha256: string | null; exclusion_reason: string | null; temporal_eligibility: string; relation_label: null };
type Snapshot = { patches?: Patch[]; input_kind: string; repository_id: string; snapshot_sha: string; documents?: Doc[]; files?: { path: string; exclusion_reason: string | null }[]; commits?: { sha: string; committer_time: string; subject: string }[]; review_state: string };
type Job = { id: string; kind: string; status: string; created_at: string; result: Snapshot | null; error: { code: string; message: string } | null };

export default function Research() {
  const [repos, setRepos] = useState<Repository[]>([]);
  const [repoId, setRepoId] = useState("");
  const [jobs, setJobs] = useState<Job[]>([]);
  const [sel, setSel] = useState<Job | null>(null);
  const [path, setPath] = useState("");
  const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);
  async function refresh() {
    const [runs, src] = await Promise.all([api<{ items: Job[] }>("/jobs?limit=100&kind=local_repository_import"), api<{ items: Repository[] }>("/repositories")]);
    setJobs(runs.items); setRepos(src.items); setRepoId(p => p || src.items[0]?.id || "");
  }
  useEffect(() => { refresh().catch(c => setErr(errorText(c))); }, []);
  useEffect(() => {
    if (!sel || !["QUEUED", "RUNNING", "RETRY_WAIT"].includes(sel.status)) return;
    const t = window.setInterval(() => { api<Job>(`/jobs/${sel.id}`).then(setSel).catch(() => undefined); refresh().catch(() => undefined); }, 1500);
    return () => clearInterval(t);
  }, [sel?.id, sel?.status]);
  async function importNow(sha?: string, source?: string) {
    setBusy(true); setErr("");
    try {
      const r = repos.find(x => x.id === (source || repoId));
      if (!r?.head_sha && !sha) throw new Error("This repository is unavailable on the server.");
      setSel(await post<Job>("/repository-imports", { repository_id: r?.id || source, snapshot_sha: sha || r!.head_sha })); setPath(""); await refresh();
    } catch (c) { setErr(errorText(c)); } finally { setBusy(false); }
  }
  const snap = sel?.result; const docs = snap?.documents || []; const doc = docs.find(d => d.path === path) || docs[0];
  return <div className="research">
    <a className="link back" href="#/settings">← Settings</a>
    <PageHead title="Research tools" lead="Immutable local Git snapshot imports and source review, used for the paper's evaluation."/>
    <ErrorBox text={err}/>
    <div className="card row">
      <label>Approved local repository <select value={repoId} onChange={e => setRepoId(e.target.value)}>{repos.map(r => <option key={r.id} value={r.id}>{r.id} ({r.state.toLowerCase()})</option>)}</select></label>
      <button disabled={busy || !repos.some(r => r.id === repoId && r.state === "AVAILABLE")} onClick={() => importNow()}>{busy ? "Queuing…" : "Import committed repository"}</button>
    </div>
    <div className="card"><h2>Import history</h2><ul className="plain-list">{jobs.map(j => <li key={j.id}><button className="link" onClick={() => api<Job>(`/jobs/${j.id}`).then(x => { setSel(x); setPath(""); })}>{j.result?.repository_id || "Import"} · {new Date(j.created_at).toLocaleString()}</button> <span className="tag tag-plain">{j.status}</span></li>)}</ul></div>
    {sel && <div className="card">
      <h2>Snapshot {snap?.snapshot_sha?.slice(0, 12) || ""} <span className="tag tag-plain">{sel.status}</span></h2>
      {sel.error && <ErrorBox text={`${sel.error.code}: ${sel.error.message}`}/>}
      {snap && <>
        <p className="muted">{snap.input_kind} · review state {snap.review_state} · {snap.files?.length || 0} files · {docs.length} decision documents</p>
        {docs.length > 0 && <><label>Decision document <select value={doc?.path || ""} onChange={e => setPath(e.target.value)}>{docs.map(d => <option key={d.path} value={d.path}>{d.path}</option>)}</select></label>
          {doc && <pre className="source">{doc.text}</pre>}</>}
        <SourceLineagePanel key={sel.id} apiKey="" targetId={sel.id} imports={jobs.filter(j => j.status === "SUCCEEDED")} repositoryId={snap.repository_id}/>
        {doc && <ReviewPanel key={sel.id + doc.path} apiKey="" jobId={sel.id} source={doc} patches={snap.patches || []}/>}
        <details><summary>Commit history</summary><ul>{snap.commits?.map(c => <li key={c.sha}>{c.subject} <code>{c.sha.slice(0, 12)}</code> <button className="link" disabled={busy} onClick={() => importNow(c.sha, snap.repository_id)}>Import this commit</button></li>)}</ul></details>
      </>}
    </div>}
  </div>;
}
