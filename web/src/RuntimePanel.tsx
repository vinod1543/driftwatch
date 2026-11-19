import { useCallback, useEffect, useState } from "react";
import type { FormEvent } from "react";

type Verdict = { id: string; spec_id: string; assumption_id: string; evaluated_at: string; status: string; reason: string; previous_status: string | null; changed: boolean; acknowledged: boolean; detail: { observed_max?: number | null; observed_min?: number | null; coverage?: number; sample_count?: number; expected_samples?: number; detail?: string; query?: string } | null };
function unitLabel(specs: Spec[]): string {
  const unit = specs.find(s => s.status === "APPROVED")?.spec?.unit;
  return typeof unit === "string" && unit ? ` (${unit})` : "";
}

type Spec = { id: string; assumption_id: string; version: number; status: string; origin: string; spec: Record<string, unknown> | null; note: string | null; created_at: string; approved_at: string | null; approved_by: string | null; interval_seconds?: number; schedule?: string };
type Recommendation = { priority: "high" | "medium" | "low" | "info"; kind: string; title: string; action: string; evidence: Record<string, unknown>; version?: string };
type Summary = { recommendations?: Recommendation[]; id: string; text: string; source_title: string; source_url: string | null; service: string; environment: string; context: string; created_at: string; spec_count: number; approved_spec_id: string | null; monitoring: boolean; latest_verdict: Verdict | null };
type Detail = Summary & { specs: Spec[] };
type Api = <T>(path: string, init?: RequestInit) => Promise<T>;

const REASONS: Record<string, string> = { WITHIN_BOUND: "within bound", TRANSIENT_EXCURSIONS_ONLY: "only brief excursions", VIOLATION_PERSISTED: "violation persisted", STALE: "evidence stale", NO_DATA: "no data in window", INSUFFICIENT_COVERAGE: "too few measurements", SCOPE_NOT_OBSERVED: "service/environment never observed", QUERY_FAILED: "query failed" };
const MARKS: Record<string, string> = { SUPPORTED: "✓", CONTRADICTED: "✗", UNCERTAIN: "?" };
const SCHEDULES: [string, string][] = [["minute", "Minute"], ["hourly", "Hour"], ["daily", "Day"], ["weekly", "Week"]];
const schedLabel = (v?: string) => SCHEDULES.find(x => x[0] === v)?.[1]?.toLowerCase() || v || "minute";
type Forecast = { status?: string; eta_days?: number | null; slope_per_day?: number; r2?: number; threshold?: number; daily?: { day: string; value: number }[] };
const earlyWarning = (items?: Recommendation[]) => items?.find(r => r.kind === "EARLY_WARNING");
const forecastOf = (r?: Recommendation) => (r?.evidence?.forecast as Forecast | undefined);
const reason = (r: string) => REASONS[r] || r;
const when = (t: string | null | undefined) => (t ? new Date(t).toLocaleString() : "never");
const safeUrl = (u: string | null) => (u && /^https?:\/\//i.test(u) ? u : null);
function msg(c: unknown) { return c instanceof Error ? c.message : "Request failed."; }

function Badge({ verdict, monitored }: { verdict: Verdict | null; monitored?: boolean }) {
  if (!verdict) return <span className="status">{monitored ? "AWAITING FIRST CHECK" : "NOT MONITORED"}</span>;
  return <span className={`status status-${verdict.status.toLowerCase()}`}>{MARKS[verdict.status] || ""} {verdict.status}</span>;
}

function ErrorBox({ text }: { text: string }) {
  return text ? <div className="error" role="alert"><pre className="rt-pre">{text}</pre></div> : null;
}

export function RuntimePanel({ apiKey }: { apiKey: string }) {
  const [showAllAlerts, setShowAllAlerts] = useState(false);
  const [items, setItems] = useState<Summary[] | null>(null);
  const [alerts, setAlerts] = useState<Verdict[]>([]);
  const [selectedId, setSelectedId] = useState("");
  const [error, setError] = useState("");
  const [showForm, setShowForm] = useState(false);

  const api = useCallback(async <T,>(path: string, init: RequestInit = {}): Promise<T> => {
    const response = await fetch(`/api/v1/runtime${path}`, { ...init, headers: { Authorization: `Bearer ${apiKey}`, "Content-Type": "application/json", ...init.headers } });
    if (!response.ok) {
      if (response.status === 401) throw new Error("The local API key was not accepted.");
      const body = await response.json().catch(() => ({}));
      const d = body.detail;
      throw new Error(typeof d === "string" ? d : d ? JSON.stringify(d, null, 2) : `Request failed (${response.status}).`);
    }
    return response.json();
  }, [apiKey]);

  const load = useCallback(async () => {
    try {
      const [list, al] = await Promise.all([api<{ items: Summary[] }>("/assumptions"), api<{ items: Verdict[] }>("/alerts")]);
      setItems(list.items); setAlerts(al.items); setError("");
    } catch (c) { setError(msg(c)); setItems(prev => prev || []); }
  }, [api]);
  useEffect(() => { void load(); const t = window.setInterval(() => void load(), 30000); return () => clearInterval(t); }, [load]);

  async function ack(id: string) {
    try { await api(`/alerts/${id}/acknowledge`, { method: "POST" }); await load(); } catch (c) { setError(msg(c)); }
  }
  const byId = (id: string) => items?.find(i => i.id === id);

  if (selectedId) return <AssumptionDetail api={api} apiKey={apiKey} id={selectedId} onBack={() => { setSelectedId(""); void load(); }}/>;
  return <section className="runtime" aria-label="Runtime assumptions">
    <div className="toolbar"><div><h2>Runtime assumptions</h2><p>Each assumption is checked against measured metrics. AI may only draft a check; a human must approve it before anything is monitored.</p></div><div className="actions"><button className="secondary" onClick={() => void load()}>Refresh</button><button onClick={() => setShowForm(s => !s)} aria-expanded={showForm}>{showForm ? "Close form" : "Add assumption"}</button></div></div>
    <ErrorBox text={error}/>
    {alerts.length > 0 && <div className="rt-alerts" role="region" aria-label="Unacknowledged alerts"><strong>{alerts.length} unacknowledged status change{alerts.length > 1 ? "s" : ""}</strong><ul>{(showAllAlerts ? alerts : alerts.slice(0, 3)).map(a => { const as = byId(a.assumption_id); return <li key={a.id}><span>{as ? <button className="link" onClick={() => setSelectedId(a.assumption_id)}>{as.source_title}</button> : "Assumption"} ({as ? `${as.service}/${as.environment}` : a.assumption_id.slice(0, 8)}): {a.previous_status || "none"} {"→"} <strong>{a.status}</strong> ({reason(a.reason)}) at {when(a.evaluated_at)}</span><button className="secondary" onClick={() => ack(a.id)}>Acknowledge</button></li>; })}</ul>{alerts.length > 3 && <button className="link" onClick={() => setShowAllAlerts(v => !v)}>{showAllAlerts ? "Show latest 3" : `Show all ${alerts.length}`}</button>}</div>}
    {showForm && <AddForm api={api} onDone={async id => { setShowForm(false); await load(); setSelectedId(id); }}/>}
    {items === null ? <p role="status">Loading assumptions...</p> : items.length === 0 ? <div className="empty"><h3>No runtime assumptions yet.</h3><p>Add an assumption from an architecture decision to start. Nothing is monitored until you approve a check.</p></div> :
      <div className="rt-scroll"><table className="rt-table"><thead><tr><th>Status</th><th>Assumption</th><th>Reason</th><th>Service / env</th><th>Source ADR</th><th>Last evaluated</th><th>Recs</th></tr></thead><tbody>{items.map(i => <tr key={i.id}><td><Badge verdict={i.latest_verdict} monitored={i.monitoring}/>{(() => { const f = forecastOf(earlyWarning(i.recommendations)); return f && typeof f.eta_days === "number" ? <> <span className="status rt-trend" title="Early warning: daily peak is trending towards the bound">{"⚠"} trending: ~{Math.max(1, Math.round(f.eta_days))} days</span></> : earlyWarning(i.recommendations) ? <> <span className="status rt-trend">{"⚠"} trending</span></> : null; })()}</td><td><button className="link" onClick={() => setSelectedId(i.id)}>{i.text.length > 120 ? i.text.slice(0, 120) + "..." : i.text}</button></td><td>{i.latest_verdict ? reason(i.latest_verdict.reason) : i.monitoring ? "not yet evaluated" : "no approved check"}</td><td>{i.service} / {i.environment}</td><td>{i.source_title}</td><td>{when(i.latest_verdict?.evaluated_at)}</td><td>{i.recommendations?.length || "-"}</td></tr>)}</tbody></table></div>}
    <PrivacyCard api={api}/>
  </section>;
}

type Privacy = { private_mode: boolean; llm_providers: { name: string; model?: string; url?: string }[]; sent_to_llm: string[]; never_sent_to_llm: string[]; access: string };
function PrivacyCard({ api }: { api: Api }) {
  const [p, setP] = useState<Privacy | null>(null); const [e, setE] = useState("");
  useEffect(() => { api<Privacy>("/privacy").then(setP).catch(c => setE(msg(c))); }, [api]);
  return <details className="rt-privacy"><summary>What DriftWatch sends to AI</summary>
    {e && <ErrorBox text={e}/>}
    {p && <>
      <p>{p.private_mode ? <span className="status rt-private">PRIVATE MODE {"—"} local AI only</span> : <span className="status">AI providers (in fallback order): {p.llm_providers.map(x => x.name).join(", ") || "none configured"}</span>}</p>
      <h4>Sent to the AI</h4><ul>{p.sent_to_llm.map((x, i) => <li key={i}>{x}</li>)}</ul>
      <h4>Never sent</h4><ul className="rt-never">{p.never_sent_to_llm.map((x, i) => <li key={i}><span aria-hidden="true">{"✓"} </span>{x} <em>(never sent)</em></li>)}</ul>
      <p><strong>Access:</strong> {p.access}</p>
      {p.private_mode && <p className="status">Small local models often fail to draft a valid check (in our tests an 8B model drafted 4 of 67). When that happens DriftWatch says UNCERTAIN instead of guessing, and you can write the check yourself.</p>}
    </>}
  </details>;
}

function Sparkline({ f }: { f: Forecast }) {
  const d = (f.daily || []).filter(x => typeof x.value === "number");
  if (d.length < 2) return null;
  const W = 200, H = 50, P = 4;
  const vals = d.map(x => x.value).concat(typeof f.threshold === "number" ? [f.threshold] : []);
  const lo = Math.min(...vals), hi = Math.max(...vals), span = hi - lo || 1;
  const y = (v: number) => H - P - ((v - lo) / span) * (H - 2 * P);
  const x = (i: number) => P + (i / (d.length - 1)) * (W - 2 * P);
  const label = `Daily peak over ${d.length} days, from ${Number(d[0].value.toPrecision(4))} to ${Number(d[d.length - 1].value.toPrecision(4))}${typeof f.threshold === "number" ? `, bound ${f.threshold}` : ""}`;
  return <svg role="img" aria-label={label} width={W} height={H} viewBox={`0 0 ${W} ${H}`} className="rt-spark"><title>{label}</title>
    {typeof f.threshold === "number" && <line x1={0} x2={W} y1={y(f.threshold)} y2={y(f.threshold)} stroke="#b4540a" strokeWidth={1} strokeDasharray="4 3"/>}
    <polyline fill="none" stroke="#2f5d8a" strokeWidth={1.5} points={d.map((v, i) => `${x(i)},${y(v.value)}`).join(" ")}/>
  </svg>;
}

function AddForm({ api, onDone }: { api: Api; onDone: (id: string) => void }) {
  const [f, setF] = useState({ text: "", source_title: "", source_url: "", service: "", environment: "", context: "" });
  const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);
  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });
  async function submit(e: FormEvent) {
    e.preventDefault(); setBusy(true); setErr("");
    try {
      const body: Record<string, string> = { ...f };
      if (!body.source_url.trim()) delete body.source_url;
      const created = await api<Summary>("/assumptions", { method: "POST", body: JSON.stringify(body) });
      onDone(created.id);
    } catch (c) { setErr(msg(c)); } finally { setBusy(false); }
  }
  return <form className="rt-form" onSubmit={submit}>
    <h3>Add assumption</h3>
    <label htmlFor="rt-text">Assumption text (verbatim from the decision)</label><textarea id="rt-text" rows={3} minLength={5} maxLength={4000} required value={f.text} onChange={set("text")}/>
    <label htmlFor="rt-title">ADR title</label><input id="rt-title" required maxLength={300} value={f.source_title} onChange={set("source_title")}/>
    <label htmlFor="rt-url">ADR URL (optional)</label><input id="rt-url" type="url" maxLength={1000} value={f.source_url} onChange={set("source_url")}/>
    <label htmlFor="rt-service">Service</label><input id="rt-service" required pattern="[A-Za-z0-9_.:\-]+" title="Letters, digits, _ . : - only" value={f.service} onChange={set("service")}/>
    <label htmlFor="rt-env">Environment</label><input id="rt-env" required pattern="[A-Za-z0-9_.:\-]+" title="Letters, digits, _ . : - only" value={f.environment} onChange={set("environment")}/>
    <label htmlFor="rt-ctx">Operator context (optional, given to the AI drafter)</label><textarea id="rt-ctx" rows={2} maxLength={4000} value={f.context} onChange={set("context")}/>
    <ErrorBox text={err}/>
    <button disabled={busy}>{busy ? "Saving..." : "Save assumption"}</button>
  </form>;
}

function acsRows(s: Record<string, unknown>): [string, string][] {
  const v = (k: string) => (s[k] === undefined || s[k] === null ? "-" : String(s[k]));
  const scope = s.scope && typeof s.scope === "object" ? Object.entries(s.scope as Record<string, string>).map(([k, x]) => `${k}="${x}"`).join(", ") : "";
  return [
    ["Metric", v("metric")],
    ["Aggregation", v("aggregation") + (s.quantile != null ? ` (quantile ${s.quantile})` : "") + (s.error_label ? ` (label ${s.error_label} ~ ${s.error_regex})` : "")],
    ["Must hold", `value ${v("comparator")} ${v("threshold")} ${v("unit")}`],
    ["Scope", scope || (s.global_scope ? "global (system-wide)" : "-")],
    ["Persistence", `${v("persistence_seconds")} s of continuous violation before it counts`],
    ["Look-back / step", `${v("lookback_seconds")} s / ${v("step_seconds")} s (rate window ${v("rate_window_seconds")} s)`],
    ["Staleness limit", `${v("max_staleness_seconds")} s`],
    ["Minimum coverage", v("min_coverage")],
    ["Interpretation notes", v("interpretation_notes")],
    ["Spec origin", v("origin")],
  ];
}

function AssumptionDetail({ api, apiKey, id, onBack }: { api: Api; apiKey: string; id: string; onBack: () => void }) {
  async function downloadReport(title: string) {
    const response = await fetch(`/api/v1/runtime/assumptions/${id}/report`, { headers: { Authorization: `Bearer ${apiKey}` } });
    if (!response.ok) throw new Error(`Report failed (${response.status})`);
    const url = URL.createObjectURL(await response.blob());
    const link = document.createElement("a");
    link.href = url;
    link.download = `driftwatch-report-${title.replace(/[^A-Za-z0-9._-]+/g, "_").slice(0, 60) || id}.md`;
    link.click();
    URL.revokeObjectURL(url);
  }
  const [a, setA] = useState<Detail | null>(null);
  const [verdicts, setVerdicts] = useState<Verdict[]>([]);
  const [specId, setSpecId] = useState("");
  const [err, setErr] = useState(""); const [info, setInfo] = useState(""); const [busy, setBusy] = useState("");
  const [editing, setEditing] = useState(false); const [json, setJson] = useState(""); const [note, setNote] = useState("");
  const [approveSched, setApproveSched] = useState("minute"); const [newSched, setNewSched] = useState("");
  const [approver, setApprover] = useState(""); const [approving, setApproving] = useState(false);

  const load = useCallback(async () => {
    try {
      const [d, v] = await Promise.all([api<Detail>(`/assumptions/${id}`), api<{ items: Verdict[] }>(`/assumptions/${id}/verdicts`)]);
      setA(d); setVerdicts(v.items); setSpecId(p => (p && d.specs.some(s => s.id === p) ? p : d.specs[d.specs.length - 1]?.id || ""));
    } catch (c) { setErr(msg(c)); }
  }, [api, id]);
  useEffect(() => { void load(); }, [load]);

  async function run(label: string, fn: () => Promise<void>) {
    setBusy(label); setErr(""); setInfo("");
    try { await fn(); await load(); } catch (c) { setErr(msg(c)); } finally { setBusy(""); }
  }
  if (!a) return <section className="runtime"><ErrorBox text={err}/>{!err && <p role="status">Loading assumption...</p>}<button className="secondary" onClick={onBack}>Back to list</button></section>;
  const spec = a.specs.find(s => s.id === specId);
  const link = safeUrl(a.source_url);
  const hasSpec = !!spec?.spec && Object.keys(spec.spec).length > 0;
  return <section className="runtime" aria-label="Assumption detail">
    <button className="secondary" onClick={onBack}>{"←"} Back to list</button>
    <button className="secondary" onClick={() => void run("report", () => downloadReport(a.source_title))}>Download evidence report</button>
    <h2 className="rt-title">{a.source_title}</h2>
    <p><Badge verdict={a.latest_verdict} monitored={a.monitoring}/> {a.service} / {a.environment}{link && <> | <a href={link} target="_blank" rel="noreferrer noopener">source link</a></>}</p>
    <blockquote className="source-text">{a.text}</blockquote>
    {a.context && <p><strong>Operator context:</strong> {a.context}</p>}
    <div className="notice"><span className="notice-label">HUMAN APPROVAL REQUIRED</span><p>AI only drafts a machine-checkable spec. It is never monitored until a person reviews and approves it.</p></div>
    <ErrorBox text={err}/>
    {info && <p role="status">{info}</p>}
    <div className="section-heading"><h3>Check spec versions</h3><span>{a.specs.length} {a.specs.length === 1 ? "version" : "versions"}</span></div>
    {a.specs.length === 0 ? <div className="empty"><p>No spec yet. Draft one with AI or write one by hand (Edit as new version).</p></div> :
      <ul className="rt-specs">{a.specs.map(s => <li key={s.id}><button className={`run-row ${s.id === specId ? "selected" : ""}`} onClick={() => { setSpecId(s.id); setEditing(false); setApproving(false); }} aria-pressed={s.id === specId}><div className="run-main"><strong>v{s.version} {"·"} {s.origin}</strong><span>{when(s.created_at)}{s.status === "APPROVED" && s.schedule ? ` · every ${schedLabel(s.schedule)}` : ""}{s.note ? ` — ${s.note}` : ""}</span></div><span className="status">{s.status}</span></button></li>)}</ul>}
    <div className="actions rt-actions">
      <button disabled={!!busy} onClick={() => run("draft", async () => { const s = await api<Spec>(`/assumptions/${id}/draft`, { method: "POST" }); setSpecId(s.id); setInfo(s.status === "DRAFT" ? "AI draft created. Review it carefully, then approve." : `AI could not produce a usable check (${s.status}). See the note below.`); })}>{busy === "draft" ? "Drafting..." : "Draft with AI"}</button>
      <button className="secondary" disabled={!!busy} onClick={() => { setEditing(e => !e); setJson(JSON.stringify(spec?.spec || {}, null, 2)); setNote(""); }}>Edit as new version</button>
      {spec?.status === "DRAFT" && <button className="secondary" disabled={!!busy} onClick={() => setApproving(x => !x)}>Approve</button>}
      {spec?.status === "APPROVED" && <button disabled={!!busy} onClick={() => run("eval", async () => { await api(`/specs/${spec.id}/evaluate`, { method: "POST" }); setInfo("Evaluation recorded."); })}>{busy === "eval" ? "Evaluating..." : "Evaluate now"}</button>}
    </div>
    {approving && spec && <form className="rt-form" onSubmit={e => { e.preventDefault(); void run("approve", async () => { await api(`/specs/${spec.id}/approve`, { method: "POST", body: JSON.stringify({ approved_by: approver, schedule: approveSched }) }); setApproving(false); setInfo("Approved. This check is now monitored."); }); }}>
      <label htmlFor="rt-approver">Your name (recorded as approver)</label><input id="rt-approver" required maxLength={100} value={approver} onChange={e => setApprover(e.target.value)}/>
      <label htmlFor="rt-sched">Check every</label><select id="rt-sched" value={approveSched} onChange={e => setApproveSched(e.target.value)}>{SCHEDULES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select>
      <p>By approving you confirm you have read the check below and that it faithfully tests the assumption.</p><button disabled={!!busy}>Confirm approval</button></form>}
    {editing && <form className="rt-form" onSubmit={e => { e.preventDefault(); void run("save", async () => { let parsed: unknown; try { parsed = JSON.parse(json); } catch { throw new Error("The spec is not valid JSON."); } const s = await api<Spec>(`/assumptions/${id}/specs`, { method: "POST", body: JSON.stringify({ spec: parsed, note }) }); setSpecId(s.id); setEditing(false); setInfo("New DRAFT version saved. It still needs approval."); }); }}>
      <label htmlFor="rt-json">Spec JSON</label><textarea id="rt-json" className="rt-json" rows={16} spellCheck={false} value={json} onChange={e => setJson(e.target.value)} required/>
      <label htmlFor="rt-note">Note (optional)</label><input id="rt-note" maxLength={2000} value={note} onChange={e => setNote(e.target.value)}/>
      <button disabled={!!busy}>{busy === "save" ? "Saving..." : "Save as new version"}</button></form>}
    {spec && <>
      {spec.status !== "DRAFT" && spec.status !== "APPROVED" && <div className={spec.status === "SUPERSEDED" ? "notice" : "error"} role="status"><strong>{spec.status}</strong><p>{spec.note || "No further explanation was recorded."}</p></div>}
      {(spec.status === "DRAFT" || spec.status === "APPROVED") && spec.note && <p><strong>Note:</strong> {spec.note}</p>}
      {spec.status === "APPROVED" && <p className="rt-sched">Checked every <strong>{schedLabel(spec.schedule)}</strong>{" "}
        <select aria-label="New check schedule" value={newSched || spec.schedule || "minute"} onChange={e => setNewSched(e.target.value)}>{SCHEDULES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select>{" "}
        <button className="secondary" disabled={!!busy} onClick={() => run("sched", async () => { await api(`/specs/${spec.id}/schedule`, { method: "POST", body: JSON.stringify({ schedule: newSched || spec.schedule || "minute" }) }); setNewSched(""); setInfo("Schedule updated."); })}>{busy === "sched" ? "Updating..." : "Update"}</button></p>}
      {spec.approved_by && <p>Approved by <strong>{spec.approved_by}</strong> at {when(spec.approved_at)}.</p>}
      {hasSpec ? <div className="rt-scroll"><table className="rt-table"><tbody>{acsRows(spec.spec!).map(([k, v]) => <tr key={k}><th scope="row">{k}</th><td>{v}</td></tr>)}</tbody></table></div> : <p>This version has no check spec to display.</p>}
    </>}
    <Recommendations items={a.recommendations}/>
    <div className="section-heading"><h3>Verdict history</h3><span>{verdicts.length} evaluations</span></div>
    {verdicts.length === 0 ? <div className="empty"><p>No evaluations yet. Approve a spec, then evaluate it (or wait for the monitor).</p></div> :
      <div className="rt-scroll"><table className="rt-table"><thead><tr><th>Time</th><th>Status</th><th>Reason</th><th>Observed max{unitLabel(a.specs)}</th><th>Coverage</th><th>Changed</th></tr></thead><tbody>{verdicts.map(v => <tr key={v.id}><td>{when(v.evaluated_at)}</td><td><Badge verdict={v}/></td><td>{reason(v.reason)}</td><td>{v.detail?.observed_max != null ? Number(v.detail.observed_max.toPrecision(4)) : "-"}</td><td>{v.detail?.coverage != null ? `${Math.round(v.detail.coverage * 100)}%` : "-"}</td><td>{v.changed ? `yes (${v.previous_status || "none"} → ${v.status})` : "no"}</td></tr>)}</tbody></table></div>}
  </section>;
}

const PRIORITY_STYLE: Record<string, { background: string; color: string }> = { high: { background: "#f6d9d5", color: "#8a1f11" }, medium: { background: "#f7e6c2", color: "#7a5200" } };
const EVIDENCE_KEYS = ["observed_min", "observed_max", "coverage", "newest_sample_age_seconds", "window_start", "evaluated_at", "query"];
function Recommendations({ items }: { items?: Recommendation[] }) {
  if (!items || items.length === 0) return null;
  return <section aria-label="Recommendations">
    <div className="section-heading"><h3>Recommendations</h3><span>{items.length}</span></div>
    <ul className="rt-specs">{items.map((r, i) => <li key={i} className="rt-card" style={{ border: "1px solid #e6eadf", borderRadius: 6, padding: "12px 14px", marginBottom: 10, background: "#fff" }}>
      <p><span className="status" style={PRIORITY_STYLE[r.priority] || { background: "#e8ebe5", color: "#4b5a46" }}>{r.priority.toUpperCase()}</span> <strong>{r.title}</strong></p>
      <p>{r.action}</p>
      {r.kind === "EARLY_WARNING" && forecastOf(r) && <><Sparkline f={forecastOf(r)!}/><p className="rt-note">{typeof forecastOf(r)!.eta_days === "number" ? `~${Math.round(forecastOf(r)!.eta_days!)} days to the bound at ${Number((forecastOf(r)!.slope_per_day ?? 0).toPrecision(3))}/day` : "Trend towards the bound"}{typeof forecastOf(r)!.r2 === "number" ? ` (R² ${forecastOf(r)!.r2!.toFixed(2)})` : ""}. Dashed line = bound.</p></>}
      <details><summary>Evidence</summary><dl>{EVIDENCE_KEYS.filter(k => r.evidence?.[k] !== undefined && r.evidence[k] !== null).map(k => <div key={k}><dt>{k}</dt><dd>{typeof r.evidence[k] === "number" ? Number((r.evidence[k] as number).toPrecision(5)) : String(r.evidence[k])}</dd></div>)}</dl></details>
    </li>)}</ul>
  </section>;
}
