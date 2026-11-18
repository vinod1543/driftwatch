import { useCallback, useEffect, useState } from "react";
import type { FormEvent } from "react";

type Repo = { id: string; owner: string; name: string; default_branch: string | null; last_commit: string | null; last_synced_at: string | null; last_error: string | null; url: string; adr_count: number; changed_count: number };
type Adr = { id: string; path: string; commit: string; change: "NEW" | "CHANGED" | "UNCHANGED" | "DELETED"; synced_at: string | null; url: string };
type Extracted = { quote: string; paraphrase: string; evidence_source: string; runtime_family: string | null; quantitative: boolean; quote_verified: boolean; line: number | null; source_url: string | null };
type Extraction = { document: { path: string; commit: string; url: string }; title: string; model: string; assumptions: Extracted[] };
type Inferred = { statement: string; anchor_quote: string; anchor_verified: boolean; runtime_family: string | null; rationale: string; origin: "INFERRED"; infer_version?: string | number; line: number | null; source_url: string | null };
type Inference = { document: { path: string; commit: string; url: string }; title: string; model: string; inferred: Inferred[] };

const when = (t: string | null | undefined) => (t ? new Date(t).toLocaleString() : "never");
const safeUrl = (u: string | null | undefined) => (u && /^https?:\/\//i.test(u) ? u : null);
function msg(c: unknown) { return c instanceof Error ? c.message : "Request failed."; }
function ErrorBox({ text }: { text: string }) { return text ? <div className="error" role="alert"><pre className="rt-pre">{text}</pre></div> : null; }
function Link({ href, children }: { href: string | null | undefined; children: React.ReactNode }) {
  const u = safeUrl(href);
  return u ? <a href={u} target="_blank" rel="noreferrer noopener">{children}</a> : <>{children}</>;
}

export function GitHubPanel({ apiKey }: { apiKey: string }) {
  const [repos, setRepos] = useState<Repo[] | null>(null);
  const [repoInput, setRepoInput] = useState("");
  const [selectedId, setSelectedId] = useState("");
  const [adrs, setAdrs] = useState<Adr[] | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState("");
  const [extractingId, setExtractingId] = useState("");
  const [extraction, setExtraction] = useState<{ adrId: string; data: Extraction } | null>(null);
  const [inferringId, setInferringId] = useState("");
  const [inference, setInference] = useState<{ adrId: string; data: Inference } | null>(null);

  const api = useCallback(async <T,>(path: string, init: RequestInit = {}): Promise<T> => {
    const response = await fetch(`/api/v1/github${path}`, { ...init, headers: { Authorization: `Bearer ${apiKey}`, "Content-Type": "application/json", ...init.headers } });
    if (!response.ok) {
      if (response.status === 401) throw new Error("The local API key was not accepted.");
      const body = await response.json().catch(() => ({}));
      const d = body.detail;
      throw new Error(typeof d === "string" ? d : d ? JSON.stringify(d, null, 2) : `Request failed (${response.status}).`);
    }
    return response.json();
  }, [apiKey]);

  const loadRepos = useCallback(async () => {
    try { const r = await api<{ items: Repo[] }>("/repositories"); setRepos(r.items); } catch (c) { setError(msg(c)); setRepos(p => p || []); }
  }, [api]);
  const loadAdrs = useCallback(async (id: string) => {
    try { const r = await api<{ items: Adr[] }>(`/repositories/${id}/adrs`); setAdrs(r.items); } catch (c) { setError(msg(c)); setAdrs([]); }
  }, [api]);
  useEffect(() => { void loadRepos(); }, [loadRepos]);

  async function connect(e: FormEvent) {
    e.preventDefault(); setBusy("connect"); setError("");
    try {
      const r = await api<Repo>("/repositories", { method: "POST", body: JSON.stringify({ repository: repoInput.trim() }) });
      setRepoInput(""); await loadRepos(); select(r.id);
    } catch (c) { setError(msg(c)); } finally { setBusy(""); }
  }
  function select(id: string) { setSelectedId(id); setAdrs(null); setExtraction(null); setError(""); void loadAdrs(id); }
  async function sync(id: string) {
    setBusy("sync:" + id); setError("");
    try { await api<Repo>(`/repositories/${id}/sync`, { method: "POST" }); await loadRepos(); if (id === selectedId) await loadAdrs(id); } catch (c) { setError(msg(c)); } finally { setBusy(""); }
  }
  async function extract(adrId: string) {
    setExtractingId(adrId); setError(""); setExtraction(null);
    try { setExtraction({ adrId, data: await api<Extraction>(`/adrs/${adrId}/extract`, { method: "POST" }) }); } catch (c) { setError(msg(c)); } finally { setExtractingId(""); }
  }

  async function infer(adrId: string) {
    setInferringId(adrId); setError(""); setInference(null);
    try { setInference({ adrId, data: await api<Inference>(`/adrs/${adrId}/infer`, { method: "POST" }) }); } catch (c) { setError(msg(c)); } finally { setInferringId(""); }
  }

  const selected = repos?.find(r => r.id === selectedId);
  return <section className="runtime" aria-label="GitHub sources">
    <div className="notice"><span className="notice-label">READ-ONLY</span><p>Read-only. DriftWatch reads ADR files at a pinned commit; AI suggestions are drafts and only exact quotes from the ADR can be tracked.</p></div>
    <form className="rt-form" onSubmit={connect}>
      <h3>Connect a repository</h3>
      <label htmlFor="gh-repo">Repository (owner/name or GitHub URL)</label>
      <input id="gh-repo" required maxLength={300} placeholder="owner/name" value={repoInput} onChange={e => setRepoInput(e.target.value)}/>
      <button disabled={busy === "connect"}>{busy === "connect" ? "Connecting..." : "Connect repository"}</button>
    </form>
    <ErrorBox text={error}/>
    <div className="section-heading"><h3>Connected repositories</h3><span>{repos?.length ?? 0}</span></div>
    {repos === null ? <p role="status">Loading repositories...</p> : repos.length === 0 ? <div className="empty"><h3>No repositories connected.</h3><p>Connect a GitHub repository to discover its ADR files.</p></div> :
      <div className="rt-scroll"><table className="rt-table"><thead><tr><th>Repository</th><th>Commit</th><th>Last synced</th><th>ADRs</th><th>Changes</th><th>Actions</th></tr></thead><tbody>{repos.map(r => <tr key={r.id}>
        <td><Link href={r.url}>{r.owner}/{r.name}</Link>{r.last_error && <div className="error" role="alert"><pre className="rt-pre">{r.last_error}</pre></div>}</td>
        <td><code>{r.last_commit ? r.last_commit.slice(0, 7) : "-"}</code></td>
        <td>{when(r.last_synced_at)}</td>
        <td>{r.adr_count}</td>
        <td>{r.changed_count > 0 ? <span className="status status-uncertain">{r.changed_count} new/changed</span> : "-"}</td>
        <td><div className="actions"><button className="secondary" onClick={() => select(r.id)} aria-pressed={r.id === selectedId}>View ADRs</button><button className="secondary" disabled={!!busy} onClick={() => sync(r.id)} aria-label={`Sync ${r.owner}/${r.name} now`}>{busy === "sync:" + r.id ? "Syncing..." : "Sync now"}</button></div></td>
      </tr>)}</tbody></table></div>}
    {selected && <>
      <div className="section-heading"><h3>ADR files in {selected.owner}/{selected.name}</h3><span>{adrs?.length ?? 0} files</span></div>
      {adrs === null ? <p role="status">Loading ADR files...</p> : adrs.length === 0 ? <div className="empty"><p>No ADR files found. Try "Sync now".</p></div> :
        <div className="rt-scroll"><table className="rt-table"><thead><tr><th>Path</th><th>Change</th><th>Commit</th><th>Synced</th><th>Action</th></tr></thead><tbody>{adrs.map(a => <tr key={a.id} style={a.change === "DELETED" ? { opacity: 0.55 } : undefined}>
          <td style={a.change === "DELETED" ? { textDecoration: "line-through" } : undefined}><Link href={a.url}>{a.path}</Link></td>
          <td>{a.change === "NEW" || a.change === "CHANGED" ? <span className="status status-uncertain">{a.change}</span> : <span className="status">{a.change}</span>}</td>
          <td><code>{a.commit.slice(0, 7)}</code></td>
          <td>{when(a.synced_at)}</td>
          <td><div className="actions"><button disabled={a.change === "DELETED" || !!extractingId || !!inferringId} onClick={() => extract(a.id)} aria-label={`Extract assumptions from ${a.path}`}>{extractingId === a.id ? "Reading..." : "Extract assumptions"}</button>
            <button className="secondary" disabled={a.change === "DELETED" || !!extractingId || !!inferringId} onClick={() => infer(a.id)} aria-label={`Find implied assumptions in ${a.path}`}>{inferringId === a.id ? "Looking..." : "Find implied assumptions"}</button></div></td>
        </tr>)}</tbody></table></div>}
    </>}
    {extractingId && <p role="status">Reading ADR with AI… this can take up to a minute.</p>}
    {extraction && <ExtractionView data={extraction.data} apiKey={apiKey}/>}
    {inferringId && <p role="status">Looking for implied assumptions… this can take up to a minute.</p>}
    {inference && <InferenceView data={inference.data} apiKey={apiKey}/>}
  </section>;
}

function InferenceView({ data, apiKey }: { data: Inference; apiKey: string }) {
  const title = data.title || data.document.path;
  return <div aria-label="Implied assumptions result">
    <div className="section-heading"><h3>Implied assumptions (inferred by AI — not written in the ADR)</h3><span>{data.inferred.length}</span></div>
    <p className="muted">These are suggestions. A person must confirm or rewrite them; DriftWatch never tracks an AI inference on its own.</p>
    <p>Draft by <code>{data.model}</code> from <Link href={data.document.url}>{data.document.path}</Link> at <code>{data.document.commit.slice(0, 7)}</code>.</p>
    {data.inferred.length === 0 && <div className="empty"><p>No implied assumptions were suggested for this ADR.</p></div>}
    <ul className="rt-specs">{data.inferred.map((a, i) => <InferredCard key={i} a={a} title={title} apiKey={apiKey}/>)}</ul>
  </div>;
}

function InferredCard({ a, title, apiKey }: { a: Inferred; title: string; apiKey: string }) {
  const [open, setOpen] = useState(false);
  const [f, setF] = useState({ text: a.statement, name: "", service: "", environment: "prod", context: "" });
  const [err, setErr] = useState(""); const [busy, setBusy] = useState(false); const [done, setDone] = useState(false);
  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });
  async function submit(e: FormEvent) {
    e.preventDefault(); setBusy(true); setErr("");
    try {
      const name = f.name.trim();
      const context = `INFERRED assumption confirmed by ${name}. Anchor passage (line ${a.line ?? "unknown"}): "${a.anchor_quote}". ${f.context}`.trim();
      const body: Record<string, string> = { text: f.text.trim(), source_title: `${title} (inferred)`, service: f.service, environment: f.environment, context };
      if (safeUrl(a.source_url)) body.source_url = a.source_url as string;
      const response = await fetch("/api/v1/runtime/assumptions", { method: "POST", headers: { Authorization: `Bearer ${apiKey}`, "Content-Type": "application/json" }, body: JSON.stringify(body) });
      if (!response.ok) {
        const b = await response.json().catch(() => ({}));
        const d = b.detail;
        throw new Error(typeof d === "string" ? d : d ? JSON.stringify(d, null, 2) : `Request failed (${response.status}).`);
      }
      setDone(true); setOpen(false);
    } catch (c) { setErr(msg(c)); } finally { setBusy(false); }
  }
  const id = `gh-inf-${Math.random().toString(36).slice(2, 8)}`;
  return <li className="rt-card">
    <p><span className="status status-uncertain">INFERRED</span> {a.runtime_family && <span className="status">RUNTIME: {a.runtime_family}</span>}</p>
    <p><strong>{a.statement}</strong></p>
    <p>Based on:</p>
    <blockquote className="source-text">{a.anchor_quote}</blockquote>
    <p>{a.line != null && <><Link href={a.source_url}>line {a.line}</Link>{" "}</>}{a.anchor_verified ? <span className="status status-supported">✓ passage found in ADR</span> : <span className="status status-failed">✗ passage not found — cannot be tracked</span>}</p>
    {a.rationale && <p className="muted">{a.rationale}</p>}
    {a.anchor_verified && (done ? <p role="status">Tracked. Open the Runtime assumptions tab to draft and approve a check.</p> : <>
      <button className="secondary" aria-expanded={open} onClick={() => setOpen(o => !o)}>{open ? "Cancel" : "Confirm & track"}</button>
      {open && <form className="rt-form" onSubmit={submit}>
        <label htmlFor={id + "-t"}>Assumption (edit to rewrite)</label><textarea id={id + "-t"} required rows={3} maxLength={4000} value={f.text} onChange={set("text")}/>
        <label htmlFor={id + "-n"}>Confirmed by</label><input id={id + "-n"} required maxLength={200} value={f.name} onChange={set("name")}/>
        <label htmlFor={id + "-s"}>Service</label><input id={id + "-s"} required pattern="[A-Za-z0-9_.:\-]+" title="Letters, digits, _ . : - only" value={f.service} onChange={set("service")}/>
        <label htmlFor={id + "-e"}>Environment</label><input id={id + "-e"} required pattern="[A-Za-z0-9_.:\-]+" title="Letters, digits, _ . : - only" value={f.environment} onChange={set("environment")}/>
        <label htmlFor={id + "-c"}>Operator context (optional)</label><textarea id={id + "-c"} rows={2} maxLength={3000} value={f.context} onChange={set("context")}/>
        <ErrorBox text={err}/>
        <button disabled={busy}>{busy ? "Saving..." : "Save as tracked assumption"}</button>
      </form>}
    </>)}
  </li>;
}

function ExtractionView({ data, apiKey }: { data: Extraction; apiKey: string }) {
  const verified = data.assumptions.filter(a => a.quote_verified);
  const unverified = data.assumptions.filter(a => !a.quote_verified);
  return <div aria-label="Extraction result">
    <div className="section-heading"><h3>Assumptions in {data.title || data.document.path}</h3><span>{verified.length} verified / {unverified.length} not verified</span></div>
    <p>Draft by <code>{data.model}</code> from <Link href={data.document.url}>{data.document.path}</Link> at <code>{data.document.commit.slice(0, 7)}</code>.</p>
    {data.assumptions.length === 0 && <div className="empty"><p>No assumptions were found in this ADR.</p></div>}
    <ul className="rt-specs">{verified.map((a, i) => <Candidate key={i} a={a} apiKey={apiKey} title={data.title || data.document.path}/>)}</ul>
    {unverified.length > 0 && <details><summary>Not verified (AI text not found in the ADR) — not trackable ({unverified.length})</summary>
      <ul>{unverified.map((a, i) => <li key={i}><blockquote className="source-text">{a.quote}</blockquote>{a.paraphrase && <p>{a.paraphrase}</p>}</li>)}</ul></details>}
  </div>;
}

function Candidate({ a, title, apiKey }: { a: Extracted; title: string; apiKey: string }) {
  const [open, setOpen] = useState(false);
  const [f, setF] = useState({ service: "", environment: "prod", context: "" });
  const [err, setErr] = useState(""); const [busy, setBusy] = useState(false); const [done, setDone] = useState(false);
  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });
  async function submit(e: FormEvent) {
    e.preventDefault(); setBusy(true); setErr("");
    try {
      await track(apiKey, a, title, f);
      setDone(true); setOpen(false);
    } catch (c) { setErr(msg(c)); } finally { setBusy(false); }
  }
  const id = `gh-${Math.random().toString(36).slice(2, 8)}`;
  return <li className="rt-card">
    <blockquote className="source-text">{a.quote}</blockquote>
    {a.paraphrase && <p>{a.paraphrase}</p>}
    <p><span className="status status-supported">✓ quote found in ADR</span> {a.line != null && <>{" "}<Link href={a.source_url}>line {a.line}</Link></>} {a.runtime_family && <>{" "}<span className="status">RUNTIME: {a.runtime_family}</span></>}</p>
    {done ? <p role="status">Tracked. Open the Runtime assumptions tab to draft and approve a check.</p> : <>
      <button className="secondary" aria-expanded={open} onClick={() => setOpen(o => !o)}>{open ? "Cancel" : "Track this assumption"}</button>
      {open && <form className="rt-form" onSubmit={submit}>
        <label htmlFor={id + "-s"}>Service</label><input id={id + "-s"} required pattern="[A-Za-z0-9_.:\-]+" title="Letters, digits, _ . : - only" value={f.service} onChange={set("service")}/>
        <label htmlFor={id + "-e"}>Environment</label><input id={id + "-e"} required pattern="[A-Za-z0-9_.:\-]+" title="Letters, digits, _ . : - only" value={f.environment} onChange={set("environment")}/>
        <label htmlFor={id + "-c"}>Operator context (optional)</label><textarea id={id + "-c"} rows={2} maxLength={4000} value={f.context} onChange={set("context")}/>
        <ErrorBox text={err}/>
        <button disabled={busy}>{busy ? "Saving..." : "Save as tracked assumption"}</button>
      </form>}
    </>}
  </li>;
}

async function track(apiKey: string, a: Extracted, title: string, f: { service: string; environment: string; context: string }) {
  const body: Record<string, string> = { text: a.quote, source_title: title, service: f.service, environment: f.environment, context: f.context };
  if (safeUrl(a.source_url)) body.source_url = a.source_url as string;
  const response = await fetch("/api/v1/runtime/assumptions", { method: "POST", headers: { Authorization: `Bearer ${apiKey}`, "Content-Type": "application/json" }, body: JSON.stringify(body) });
  if (!response.ok) {
    const b = await response.json().catch(() => ({}));
    const d = b.detail;
    throw new Error(typeof d === "string" ? d : d ? JSON.stringify(d, null, 2) : `Request failed (${response.status}).`);
  }
}
