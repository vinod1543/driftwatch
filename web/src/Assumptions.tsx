// Assumptions: the list of everything watched, and one page per assumption
// that guides the user through: set up a check → approve it → watch results.
import { useCallback, useEffect, useMemo, useState } from "react";
import type { FormEvent } from "react";
import { api, download, errorText, post } from "./api";
import { GuidedCheck } from "./GuidedCheck";
import { ForecastPanel } from "./ForecastPanel";
import type { User } from "./api";
import { Card, Empty, ErrorBox, Explainer, ExtLink, Info, PageHead, Spinner, StatusPill, Toast, go } from "./ui";
import {
  SCHEDULES, SPEC_STATUS, STATUS, ago, checkSentence, num, originText, reasonText, ruleSentence,
  scheduleText, statusOf, technicalRows, verdictKey, when,
} from "./words";
import type { Assumption, AssumptionDetail, Recommendation, Spec, StatusKey, Verdict } from "./words";

// =============== List ===============
const FILTERS: [string, string][] = [["", "All"], ["broken", "Broken"], ["unsure", "Can't tell"], ["holding", "Still true"], ["setup", "Not checked yet"]];

export function AssumptionList({ filter }: { filter: string }) {
  const [items, setItems] = useState<Assumption[] | null>(null);
  const [err, setErr] = useState(""); const [q, setQ] = useState(""); const [adding, setAdding] = useState(false);
  const load = useCallback(async () => {
    try { setItems((await api<{ items: Assumption[] }>("/runtime/assumptions")).items); setErr(""); } catch (c) { setErr(errorText(c)); setItems(p => p || []); }
  }, []);
  useEffect(() => { void load(); const t = window.setInterval(() => void load(), 30000); return () => clearInterval(t); }, [load]);
  const match = (k: StatusKey) => !filter || (filter === "setup" ? k === "setup" || k === "waiting" : k === filter);
  const shown = (items || []).filter(i => match(statusOf(i)) && (!q || (i.text + i.source_title + i.service).toLowerCase().includes(q.toLowerCase())));
  return <>
    <PageHead title="Assumptions" lead="Everything DriftWatch is watching for you, and its latest answer.">
      <button onClick={() => setAdding(a => !a)}>{adding ? "Close" : "+ Add one by hand"}</button>
    </PageHead>
    <Explainer id="assumptions" title="What you see here">
      <p>Each row is an assumption taken from one of your decisions. Once its check is approved, DriftWatch measures the live system on a schedule and shows one of three answers: <strong>Still true</strong>, <strong>Broken</strong> or <strong>Can't tell</strong>. Click a row to see why, the evidence, and what to do.</p>
      <p>Most assumptions are added from the <a href="#/decisions">Decisions</a> page. Use “Add one by hand” for an assumption that isn't in GitHub.</p>
    </Explainer>
    <ErrorBox text={err}/>
    {adding && <AddForm onDone={id => go(`/assumptions/${id}`)}/>}
    <div className="filters">
      <div className="chips" role="group" aria-label="Filter by answer">{FILTERS.map(([k, l]) => <a key={k} className={`chip ${filter === k ? "active" : ""}`} href={k ? `#/assumptions/all/${k}` : "#/assumptions"}>{l}</a>)}</div>
      <input className="search" type="search" placeholder="Search assumptions…" value={q} onChange={e => setQ(e.target.value)} aria-label="Search assumptions"/>
    </div>
    {items === null ? <Spinner label="Loading…"/> : items.length === 0 ? <Empty title="No assumptions yet" action={<button onClick={() => go("/decisions")}>Find assumptions in your decisions</button>}>Start from the Decisions page: open a decision record and choose “Watch this assumption”.</Empty> :
      shown.length === 0 ? <Empty title="Nothing matches this filter"/> :
      <div className="list">{shown.map(i => <a key={i.id} className="list-row" href={`#/assumptions/${i.id}`}>
        <StatusPill k={statusOf(i)}/>
        <span className="list-main"><strong>{i.text}</strong><span className="muted">From {i.source_title} · {i.service} in {i.environment}</span></span>
        <span className="list-side muted">{i.monitoring ? `Checked ${ago(i.latest_verdict?.evaluated_at)}` : "Not set up"}{(i.recommendations?.length || 0) > 0 && <span className="tag tag-new">{i.recommendations!.length} to-do</span>}</span>
      </a>)}</div>}
  </>;
}

function AddForm({ onDone }: { onDone: (id: string) => void }) {
  const [f, setF] = useState({ text: "", source_title: "", source_url: "", service: "", environment: "prod", context: "" });
  const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);
  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });
  async function submit(e: FormEvent) {
    e.preventDefault(); setBusy(true); setErr("");
    try { const body: Record<string, string> = { ...f }; if (!body.source_url.trim()) delete body.source_url; onDone((await post<Assumption>("/runtime/assumptions", body)).id); }
    catch (c) { setErr(errorText(c)); } finally { setBusy(false); }
  }
  return <Card title="Add an assumption by hand"><form className="form" onSubmit={submit}>
    <label>The assumption <span className="hint">(copy the sentence from your decision)</span><textarea rows={2} required minLength={5} maxLength={4000} placeholder="e.g. The checkout service will handle fewer than 100 requests per second." value={f.text} onChange={set("text")}/></label>
    <div className="two-col">
      <label>Which decision is it from?<input required maxLength={300} placeholder="e.g. ADR 7: Use a single database" value={f.source_title} onChange={set("source_title")}/></label>
      <label>Link to the decision <span className="hint">(optional)</span><input type="url" maxLength={1000} placeholder="https://…" value={f.source_url} onChange={set("source_url")}/></label>
      <label>Service <Info>The service name in your monitoring, e.g. <code>front-end</code>.</Info><input required pattern="[A-Za-z0-9_.:\-]+" title="Letters, numbers and _ . : - only" value={f.service} onChange={set("service")}/></label>
      <label>Environment <Info>Usually <code>prod</code> for the live system.</Info><input required pattern="[A-Za-z0-9_.:\-]+" title="Letters, numbers and _ . : - only" value={f.environment} onChange={set("environment")}/></label>
    </div>
    <label>Anything the AI should know? <span className="hint">(optional)</span><textarea rows={2} maxLength={4000} value={f.context} onChange={set("context")}/></label>
    <ErrorBox text={err}/><button disabled={busy}>{busy ? "Saving…" : "Save and set up its check"}</button>
  </form></Card>;
}

// =============== One assumption ===============
export function AssumptionPage({ id, user, onChange }: { id: string; user: User; onChange: () => void }) {
  const [a, setA] = useState<AssumptionDetail | null>(null);
  const [verdicts, setVerdicts] = useState<Verdict[]>([]);
  const [err, setErr] = useState(""); const [toast, setToast] = useState(""); const [busy, setBusy] = useState("");
  const [editing, setEditing] = useState(false);
  const [guided, setGuided] = useState(false);
  const load = useCallback(async () => {
    try {
      const [d, v] = await Promise.all([api<AssumptionDetail>(`/runtime/assumptions/${id}`), api<{ items: Verdict[] }>(`/runtime/assumptions/${id}/verdicts`)]);
      setA(d); setVerdicts(v.items);
    } catch (c) { setErr(errorText(c)); }
  }, [id]);
  useEffect(() => { void load(); const t = window.setInterval(() => void load(), 30000); return () => clearInterval(t); }, [load]);
  const clearToast = useCallback(() => setToast(""), []);

  async function run(label: string, fn: () => Promise<string | void>) {
    setBusy(label); setErr("");
    try { const m = await fn(); if (m) setToast(m); await load(); onChange(); } catch (c) { setErr(errorText(c)); } finally { setBusy(""); }
  }
  if (!a) return err ? <><a className="link" href="#/assumptions">← All assumptions</a><ErrorBox text={err}/></> : <Spinner label="Loading…"/>;

  const approved = a.specs.find(s => s.status === "APPROVED");
  const latestDraft = [...a.specs].reverse().find(s => s.version > (approved?.version || 0));
  const k = statusOf(a);
  const stage = approved ? 3 : latestDraft && latestDraft.status === "DRAFT" ? 2 : 1;

  const draftAI = () => run("draft", async () => {
    const s = await post<Spec>(`/runtime/assumptions/${id}/draft`);
    setEditing(false);
    return s.status === "DRAFT" ? "AI suggested a check. Please review it below." : "Please define the measurement and limit.";
  });

  return <>
    <a className="link back" href="#/assumptions">← All assumptions</a>
    <div className="a-head">
      <div>
        <StatusPill k={k} large/>
        <h1 className="a-title">{a.text}</h1>
        <p className="muted">From <ExtLink href={a.source_url}>{a.source_title}</ExtLink> · service <strong>{a.service}</strong> in <strong>{a.environment}</strong> · added {ago(a.created_at)}</p>
      </div>
      <button className="secondary" onClick={() => run("report", async () => { await download(`/runtime/assumptions/${id}/report`, `driftwatch-evidence-${id.slice(0, 8)}.md`); return "Evidence report downloaded."; })}>⇩ Evidence report</button>
    </div>
    <ErrorBox text={err} onClose={() => setErr("")}/>
    <Toast text={toast} onDone={clearToast}/>

    {/* ---- Progress ---- */}
    <ol className="stepper" aria-label="Setup progress">
      {["Set up how to check it", "Review and approve", "Watching"].map((t, i) => <li key={t} className={stage > i + 1 ? "done" : stage === i + 1 ? "current" : ""}><span>{stage > i + 1 ? "✓" : i + 1}</span>{t}</li>)}
    </ol>

    {/* ---- Stage 3: the answer ---- */}
    {approved?.spec && <StatusCard a={a} k={k} spec={approved} busy={busy} onCheck={() => run("eval", async () => { const v = await post<Verdict>(`/runtime/specs/${approved.id}/evaluate`); return `Checked now: ${STATUS[verdictKey(v.status)].label}.`; })}/>}
    <ForecastPanel approved={approved} verdict={a.latest_verdict}/>
    <HistoricalEvidence key={id} a={a} verdicts={verdicts} busy={!!busy} lookup={(v, strategy, cap) => run("recover", async () => {
      await post(`/runtime/verdicts/${v.id}/recoveries`, { strategy, max_calls: strategy === "selective" ? 6 : 2, max_bytes: cap });
      return "Archive check recorded. Live monitoring is unchanged.";
    })}/>
    {approved && <Recommendations items={a.recommendations}/>}
    {(a.latest_verdict || a.reviews.length > 0) && <DecisionReviews a={a} busy={!!busy} save={(v, outcome, rationale, done) => run("review", async () => {
      await post(`/runtime/verdicts/${v.id}/reviews`, { outcome, rationale });
      done();
      return "Review saved with the original evidence.";
    })}/>}

    {/* ---- Stage 1: no draft yet (or AI failed) ---- */}
    {latestDraft && latestDraft.status !== "DRAFT" && !editing && !guided && <div className="alert alert-warn"><strong>{SPEC_STATUS[latestDraft.status] || latestDraft.status}.</strong> {latestDraft.note || ""} Use guided setup or enter a check manually.</div>}
    {stage === 1 && !editing && !guided && <Card title="Step 1 · How should DriftWatch check this?">
      <p>A <strong>check</strong> turns the sentence into something measurable: <em>what</em> to measure, the <em>limit</em>, and <em>how long</em> the limit must be crossed before it counts.</p>
      <div className="choice-grid">
        <button className="choice" disabled={!!busy} onClick={() => setGuided(true)}><strong>Guided setup</strong><span>Choose from actual service measurements and explain the limit. Useful when the decision says “fast” or “low demand”.</span></button>
        <button className="choice" disabled={!!busy} onClick={draftAI}><strong>{busy === "draft" ? "AI is thinking…" : "✨ Let AI suggest a check"}</strong><span>Use a limit written in the assumption or notes. You’ll be asked to clarify uncertain matches.</span></button>
        <button className="choice" onClick={() => setEditing(true)}><strong>✎ Write it myself</strong><span>Fill in a short form: what to measure, the limit and the time window.</span></button>
      </div>
    </Card>}

    {/* ---- Stage 2: review a draft ---- */}
    {guided && <GuidedCheck a={a} busy={!!busy} cancel={() => setGuided(false)}
      save={(spec, note) => run("save", async () => { await post(`/runtime/assumptions/${id}/specs`, { spec, note }); setGuided(false); return "Review the measurement and limit before approval."; })}/>}
    {latestDraft?.status === "DRAFT" && latestDraft.spec && !editing && !guided && <ApproveCard key={latestDraft.id} spec={latestDraft} user={user} busy={busy} replacing={!!approved}
      onApprove={(schedule) => run("approve", async () => { await post(`/runtime/specs/${latestDraft.id}/approve`, { approved_by: user.name, schedule }); return "Approved. DriftWatch is now watching this assumption."; })}
      onEdit={() => setEditing(true)} onRedraft={draftAI}/>}

    {editing && <SpecEditor base={latestDraft?.spec || approved?.spec || null} a={a} busy={busy} onCancel={() => setEditing(false)}
      onSave={(spec, note) => run("save", async () => { await post(`/runtime/assumptions/${id}/specs`, { spec, note }); setEditing(false); return "Saved. Now review and approve it."; })}/>}

    {/* ---- Stage 3: how it's checked ---- */}
    {approved?.spec && !editing && !guided && <Card title="How it's checked" actions={<div className="row"><button className="secondary small" onClick={() => setGuided(true)}>Guided setup</button><button className="secondary small" onClick={() => setEditing(true)}>Change the check</button></div>}>
      <p className="sentence">{checkSentence(approved.spec)}</p>
      <p>{ruleSentence(approved.spec)}</p>
      {approved.note && <p>{approved.note}</p>}
      <p className="muted">Approved by <strong>{approved.approved_by}</strong> on {when(approved.approved_at)} · {originText(approved.origin)}</p>
      <Schedule spec={approved} busy={busy} onSet={s => run("sched", async () => { await post(`/runtime/specs/${approved.id}/schedule`, { schedule: s }); return `Schedule changed to ${scheduleText(s).toLowerCase()}.`; })}/>
      <TechDetails spec={approved.spec}/>
    </Card>}

    {verdicts.length > 0 && <History verdicts={verdicts} specs={a.specs}/>}

    {a.context && <Card title="Notes"><p>{a.context}</p></Card>}
    {a.specs.length > 0 && <details className="card versions"><summary>Version history of this check ({a.specs.length})</summary>
      <ul>{[...a.specs].reverse().map(s => <li key={s.id}><strong>Version {s.version}</strong> · {SPEC_STATUS[s.status] || s.status} · {originText(s.origin)} · {when(s.created_at)}{s.approved_by && <> · approved by {s.approved_by}</>}{s.note && <div className="muted">{s.note}</div>}</li>)}</ul></details>}
  </>;
}

const OUTCOMES: Record<string, string> = {
  INVESTIGATE: "Investigate further", RETAIN: "Keep the decision", REVISE: "Revise the decision", SUPERSEDE: "Replace the decision",
};
const lookupNames: Record<string, string> = {
  selective: "Individual readings", timed_range: "Timing-aware range", span: "First to last gap",
};

function HistoricalEvidence({ a, verdicts, busy, lookup }: {
  a: AssumptionDetail; verdicts: Verdict[]; busy: boolean; lookup: (v: Verdict, strategy: string, cap: number) => void;
}) {
  const [id, setId] = useState("");
  const [strategy, setStrategy] = useState("selective");
  const [cap, setCap] = useState(16384);
  const eligible = verdicts.filter(v => v.recoverable);
  const versions = new Map(a.specs.map(s => [s.id, s.version]));
  const selected = eligible.find(v => v.id === id);
  if (!eligible.length && !a.recoveries?.length) return null;
  return <Card title="Historical evidence">
    <p>Check missing readings against the archive. The original verdict and alerts stay unchanged.</p>
    {eligible.length > 0 && (a.archive_enabled ? <>
      <label>Uncertain check
        <select value={selected?.id ?? ""} onChange={e => setId(e.target.value)} disabled={busy}>
          <option value="">Choose a check</option>
          {eligible.map(v => <option key={v.id} value={v.id}>{when(v.evaluated_at)} · v{versions.get(v.spec_id)} · {v.id.slice(0, 8)}</option>)}
        </select>
      </label>
      {selected && <p>{reasonText(selected.reason)}</p>}
      <label>Archive lookup
        <select value={strategy} onChange={e => setStrategy(e.target.value)} disabled={busy}>
          {Object.entries(lookupNames).map(([k, name]) => <option key={k} value={k}>{name}</option>)}
        </select>
      </label>
      <p className="muted">{strategy === "timed_range"
        ? "Checks gaps that could affect the duration of a breach. A small budget may cover only part of the range."
        : strategy === "span" ? "Checks the entire interval between the first and last missing readings."
        : "Checks one missing reading at a time, up to three readings."}</p>
      <label>Response limit
        <select value={cap} onChange={e => setCap(Number(e.target.value))} disabled={busy}>
          {[512, 1024, 4096, 16384].map(b => <option key={b} value={b}>{b.toLocaleString()} bytes</option>)}
        </select>
      </label>
      <div className="row">
        <button className="secondary" disabled={busy || !selected} onClick={() => selected && lookup(selected, strategy, cap)}>Check archive</button>
        <span className="muted">Up to {strategy === "selective" ? 6 : 2} requests per check</span>
      </div>
    </> : <p className="muted">A historical archive has yet to be connected.</p>)}
    {a.recoveries?.map(r => <div className="review-entry" key={r.id}>
      <strong>{STATUS[verdictKey(r.status)].label}</strong> · {when(r.evaluated_at)} · v{versions.get(r.spec_id)} · {r.verdict_id.slice(0, 8)}
      <p>{reasonText(r.reason)}</p>
      <p>{lookupNames[r.strategy]} · Queried {r.ranges.map(([x,y]) => x === y ? x : `${x}–${y}`).join(", ")} s from the window start.{r.accepted_offsets.length > 0 && ` Accepted at ${r.accepted_offsets.join(", ")} s.`}</p>
      <p className="muted">{r.recovered_count} recovered · {r.calls} requests · {r.body_bytes.toLocaleString()} of {r.max_bytes.toLocaleString()} bytes · {r.stop.toLowerCase().replaceAll("_", " ")}</p>
      <small>Checked by {r.requested_by} · {when(r.created_at)}</small>
    </div>)}
  </Card>;
}

function DecisionReviews({ a, busy, save }: {
  a: AssumptionDetail; busy: boolean; save: (v: Verdict, outcome: string, rationale: string, done: () => void) => Promise<void>;
}) {
  const [evidence, setEvidence] = useState<Verdict | null>(null);
  const [outcome, setOutcome] = useState("");
  const [why, setWhy] = useState("");
  function reset() { setEvidence(null); setWhy(""); setOutcome(""); }
  const versions = new Map(a.specs.map(s => [s.id, s.version]));
  const latest = a.reviews[0]?.id || "";
  return <Card title="Architecture review" actions={a.latest_verdict && !evidence &&
    <button className="secondary small" disabled={busy} onClick={() => setEvidence(a.latest_verdict)}>Record a review</button>}>
    {evidence ? <form className="form" onSubmit={e => { e.preventDefault(); void save(evidence, outcome, why, reset); }}>
      <p>Reviewing version {versions.get(evidence.spec_id)} · {when(evidence.evaluated_at)} · {reasonText(evidence.reason)}</p>
      <label>What should happen next?<select required value={outcome} onChange={e => setOutcome(e.target.value)}>
        <option value="">Choose an outcome</option>{Object.entries(OUTCOMES).map(([k,v]) => <option key={k} value={k}>{v}</option>)}
      </select></label>
      <label>Why? Include any follow-up work.<textarea required maxLength={2000} rows={3} value={why} onChange={e => setWhy(e.target.value)}/></label>
      <p className="muted">This adds a permanent note to the evidence report. The source decision and running check stay unchanged.</p>
      <div className="row"><button disabled={busy || !why.trim() || !outcome}>Save review</button>
        <button type="button" className="secondary" disabled={busy} onClick={reset}>Cancel</button></div>
    </form> : !latest && <p className="muted">Record whether this evidence changes the decision and why.</p>}
    {a.reviews.map(r => <div className="review-entry" key={r.id}>
      <strong>{OUTCOMES[r.outcome]}</strong> · {r.reviewed_by} · {when(r.created_at)}
      <p>{r.rationale}</p><small>Version {versions.get(r.spec_id)} · {r.status} · measured {when(r.evaluated_at)}</small>
    </div>)}
  </Card>;
}

function StatusCard({ a, k, spec, busy, onCheck }: { a: AssumptionDetail; k: StatusKey; spec: Spec; busy: string; onCheck: () => void }) {
  const v = a.latest_verdict;
  const s = spec.spec || {};
  return <section className={`status-card sc-${k}`}>
    <div>
      <h2>{k === "holding" ? "This assumption is still true." : k === "broken" ? "This assumption is broken." : k === "unsure" ? "DriftWatch can't tell right now." : "Waiting for the first check."}</h2>
      <p>{v ? reasonText(v.reason) : "The first result will appear within a minute or at the next scheduled check."}</p>
      {v?.detail && v.detail.observed_max != null && <p className="sc-numbers">Observed range <strong>{num(v.detail.observed_min)} – {num(v.detail.observed_max)} {String(s.unit || "")}</strong> · limit {String(s.comparator)} {num(s.threshold)} {String(s.unit || "")}{v.detail.coverage != null && <> · measurements available for {Math.round(v.detail.coverage * 100)}% of the window <Info>Confirming the assumption requires {Math.round(Number(s.min_coverage ?? 0.8) * 100)}% coverage. A proven breach still counts if later data is missing.</Info></>}</p>}
      {v?.detail && <p>Version {spec.version} · {v.detail.sample_count ?? 0} of {v.detail.expected_samples ?? 0} usable points
        {!!v.detail.discarded_points && <> · {v.detail.discarded_points} excluded without fresh scrapes</>}
        {!!v.detail.longest_violation_seconds && <> · longest breach {num(v.detail.longest_violation_seconds)} s</>}</p>}
      {k === "broken" && <p className="sc-action">Review “{a.source_title}”. A breach was recorded during this window. {(v?.detail?.stale || v?.detail?.under_covered) && "The evidence is incomplete. Check whether the breach is still happening."}</p>}
      <p className="muted">Last checked {ago(v?.evaluated_at)} · {scheduleText(spec.schedule).toLowerCase()} · {STATUS[k].tech}</p>
    </div>
    <button disabled={!!busy} onClick={onCheck}>{busy === "eval" ? "Checking…" : "Check now"}</button>
  </section>;
}

function ApproveCard({ spec, user, busy, replacing, onApprove, onEdit, onRedraft }: { spec: Spec; user: User; busy: string; replacing: boolean; onApprove: (s: string) => void; onEdit: () => void; onRedraft: () => void }) {
  const [sched, setSched] = useState("minute"); const [ok, setOk] = useState(false);
  const s = spec.spec!;
  return <Card title={replacing ? "A new version of the check is waiting for approval" : "Step 2 · Review and approve the check"} className="approve-card">
    <p className="muted">{originText(spec.origin)}. Read it carefully: is this really what the assumption means?</p>
    <p className="sentence">{checkSentence(s)}</p>
    {spec.note && <p>{spec.note}</p>}
    <p>Measurement <code>{String(s.metric)}</code> · {Object.entries(s.scope as Record<string, string>).map(([k,v]) => `${k}=${v}`).join(" · ")}</p>
    <p>{ruleSentence(s)}</p>
    {String(s.interpretation_notes || "") && <p className="muted">AI's note: {String(s.interpretation_notes)}</p>}
    <TechDetails spec={s}/>
    <div className="approve-box">
      <label>How often should DriftWatch check? <select value={sched} onChange={e => setSched(e.target.value)}>{SCHEDULES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
      <label className="checkbox"><input type="checkbox" checked={ok} onChange={e => setOk(e.target.checked)}/> I have read this check and it correctly tests the assumption.</label>
      <div className="row">
        <button disabled={!ok || !!busy} onClick={() => onApprove(sched)}>{busy === "approve" ? "Approving…" : `Approve as ${user.name}`}</button>
        <button className="secondary" disabled={!!busy} onClick={onEdit}>Change something</button>
        <button className="secondary" disabled={!!busy} onClick={onRedraft}>{busy === "draft" ? "Asking AI…" : "Ask AI again"}</button>
      </div>
      {replacing && <p className="muted">Approving replaces the check that is running now.</p>}
    </div>
  </Card>;
}

function Schedule({ spec, busy, onSet }: { spec: Spec; busy: string; onSet: (s: string) => void }) {
  const [v, setV] = useState(spec.schedule || "minute");
  return <div className="row schedule"><label>Check <select value={v} onChange={e => setV(e.target.value)}>{SCHEDULES.map(([x, l]) => <option key={x} value={x}>{l.toLowerCase()}</option>)}</select></label>
    {v !== (spec.schedule || "minute") && <button className="secondary small" disabled={!!busy} onClick={() => onSet(v)}>Save schedule</button>}</div>;
}

function TechDetails({ spec }: { spec: Record<string, unknown> }) {
  return <details className="tech"><summary>Show technical details</summary>
    <table className="kv"><tbody>{technicalRows(spec).map(([k, v, why]) => <tr key={k}><th scope="row">{k}</th><td><code>{v}</code><div className="muted">{why}</div></td></tr>)}</tbody></table>
  </details>;
}

// ---------- Writing / changing a check by hand ----------
const AGG: [string, string][] = [["RATE_SUM", "Count per second (e.g. requests per second)"], ["ERROR_RATIO", "Share that fail (error rate, 0 to 1)"], ["HISTOGRAM_QUANTILE", "Response time percentile (e.g. 95% faster than…)"], ["GAUGE_SUM", "Current total (e.g. open connections)"], ["GAUGE_MAX", "Highest on any instance (e.g. memory)"]];
const CMP: [string, string][] = [["<=", "stay at or below"], ["<", "stay below"], [">=", "stay at or above"], [">", "stay above"]];
const DEFAULTS = { metric: "", aggregation: "RATE_SUM", comparator: "<=", threshold: "", unit: "requests/s", rate_window_seconds: 60, lookback_seconds: 600, step_seconds: 15, persistence_seconds: 120, min_coverage: 0.8, max_staleness_seconds: 60, quantile: null, error_label: null, error_regex: null, global_scope: false, interpretation_notes: "", origin: "HUMAN", schema_version: "acs-v1" };

function SpecEditor({ base, a, busy, onSave, onCancel }: { base: Record<string, unknown> | null; a: Assumption; busy: string; onSave: (spec: Record<string, unknown>, note: string) => void; onCancel: () => void }) {
  const start = useMemo(() => {
    const b: Record<string, unknown> = { ...DEFAULTS, ...(base || {}), origin: "HUMAN" };
    delete b.spec_id; delete b.assumption_id; delete b.assumption_text;
    const scope = (b.scope && typeof b.scope === "object" ? b.scope : {}) as Record<string, string>;
    b.scope = { ...scope, service: a.service, [scope.environment ? "environment" : "env"]: a.environment };
    return b;
  }, [base, a]);
  const [s, setS] = useState<Record<string, unknown>>(start);
  const [note, setNote] = useState(""); const [raw, setRaw] = useState(false); const [json, setJson] = useState(""); const [err, setErr] = useState("");
  const scope = s.scope as Record<string, string>;
  const set = (k: string, v: unknown) => {
    if (k !== "aggregation") { setS({ ...s, [k]: v }); return; }
    setS({ ...s, aggregation: v, threshold: "", metric: "",
      unit: v === "ERROR_RATIO" ? "ratio" : v === "HISTOGRAM_QUANTILE" ? "seconds" : v === "RATE_SUM" ? "events/s" : "",
      quantile: v === "HISTOGRAM_QUANTILE" ? 0.95 : null,
      error_label: v === "ERROR_RATIO" ? "status_code" : null, error_regex: v === "ERROR_RATIO" ? "5.." : null });
  };
  function submit(e: FormEvent) {
    e.preventDefault(); setErr("");
    if (raw) { try { onSave(JSON.parse(json), note); } catch { setErr("The technical text is not valid JSON."); } return; }
    onSave(s, note);
  }
  return <Card title="Write the check"><form className="form" onSubmit={submit}>
    {!raw ? <>
      <p className="sentence preview">{s.threshold === "" ? "Enter the measurement and limit to preview your check." : checkSentence(s)} {ruleSentence(s)}</p>
      <div className="two-col">
        <label>What kind of number? <select value={String(s.aggregation)} onChange={e => set("aggregation", e.target.value)}>{AGG.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
        <label>Measurement name in Prometheus <Info>The metric your monitoring records, e.g. <code>request_duration_seconds_count</code> for request counts. Ask your operations team if unsure, or let AI suggest a check instead.</Info><input required value={String(s.metric)} onChange={e => set("metric", e.target.value)}/></label>
        {s.aggregation === "HISTOGRAM_QUANTILE" && <label>Percentile (0 to 1) <Info>0.95 means “95% of requests are faster than the limit”.</Info><input type="number" step="0.01" min="0.01" max="0.999" required value={String(s.quantile ?? 0.95)} onChange={e => set("quantile", Number(e.target.value))}/></label>}
        {s.aggregation === "ERROR_RATIO" && <><label>Label that marks an error <Info>Usually <code>status_code</code>.</Info><input required value={String(s.error_label ?? "status_code")} onChange={e => set("error_label", e.target.value)}/></label>
          <label>Which values count as errors <Info>A pattern, e.g. <code>5..</code> for all 500-range codes.</Info><input required value={String(s.error_regex ?? "5..")} onChange={e => set("error_regex", e.target.value)}/></label></>}
        <label>It must… <select value={String(s.comparator)} onChange={e => set("comparator", e.target.value)}>{CMP.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
        <label>Limit <input type="number" step="any" required value={String(s.threshold)} onChange={e => set("threshold", e.target.value === "" ? "" : Number(e.target.value))}/></label>
        <label>Unit <span className="hint">(for display)</span><input required value={String(s.unit || "")} onChange={e => set("unit", e.target.value)}/></label>
        <label>Service <input readOnly value={scope.service}/></label>
        <label>Environment <input readOnly value={scope.env || scope.environment}/></label>
        <label>Counts as broken after (minutes) <Info>Short spikes are normal. Only a crossing that lasts this long counts.</Info><input type="number" min="0" step="0.5" required value={Number(s.persistence_seconds) / 60} onChange={e => set("persistence_seconds", Math.round(Number(e.target.value) * 60))}/></label>
        <label>Look at the last (minutes) <Info>How much recent history each check reads. Must be longer than the time above.</Info><input type="number" min="1" step="1" required value={Number(s.lookback_seconds) / 60} onChange={e => set("lookback_seconds", Math.round(Number(e.target.value) * 60))}/></label>
      </div>
    </> : <label>Technical form (JSON) <textarea className="mono" rows={16} spellCheck={false} value={json} onChange={e => setJson(e.target.value)}/></label>}
    <label>Why this change? <span className="hint">(optional, kept in the version history)</span><input maxLength={2000} value={note} onChange={e => setNote(e.target.value)}/></label>
    <ErrorBox text={err}/>
    <div className="row"><button disabled={!!busy}>{busy === "save" ? "Saving…" : "Save (you approve it next)"}</button><button type="button" className="secondary" onClick={onCancel}>Cancel</button>
      <button type="button" className="link" onClick={() => { if (!raw) setJson(JSON.stringify(s, null, 2)); setRaw(r => !r); }}>{raw ? "Back to the simple form" : "Advanced: edit the technical form"}</button></div>
  </form></Card>;
}

// ---------- Recommendations and history ----------
const PRIORITY: Record<string, [string, string]> = { high: ["Important", "tag-gone"], medium: ["Worth a look", "tag-new"], low: ["For information", "tag-plain"], info: ["For information", "tag-plain"] };
const EVIDENCE_NAMES: Record<string, string> = { observed_max: "Highest value", observed_min: "Lowest value", coverage: "Share of window with measurements", newest_sample_age_seconds: "Age of newest measurement (s)", window_start: "Window start", evaluated_at: "Checked at", query: "Prometheus query" };
function Recommendations({ items }: { items?: Recommendation[] }) {
  if (!items || items.length === 0) return null;
  return <Card title="What should you do?">
    <ul className="recs">{items.map((r, i) => <li key={i}>
      <span className={`tag ${PRIORITY[r.priority]?.[1] || "tag-plain"}`}>{PRIORITY[r.priority]?.[0] || r.priority}</span>
      <div><strong>{r.title}</strong><p>{r.action}</p>
        <details><summary>Evidence</summary><dl className="evidence">{Object.keys(EVIDENCE_NAMES).filter(k => r.evidence?.[k] != null).map(k => <div key={k}><dt>{EVIDENCE_NAMES[k]}</dt><dd>{k === "coverage" ? `${Math.round(Number(r.evidence[k]) * 100)}%` : typeof r.evidence[k] === "number" ? num(r.evidence[k], 5) : <code>{String(r.evidence[k])}</code>}</dd></div>)}</dl></details>
      </div>
    </li>)}</ul>
  </Card>;
}

function History({ verdicts, specs }: { verdicts: Verdict[]; specs: Spec[] }) {
  const byId = new Map(specs.map(s => [s.id, s]));
  const [all, setAll] = useState(false);
  const rows = all ? verdicts : verdicts.slice(0, 8);
  return <Card title="History" actions={<span className="muted">{verdicts.length} checks</span>}>
    <div className="table-wrap"><table className="table"><thead><tr><th>When</th><th>Version</th><th>Answer</th><th>What happened</th><th>Highest value</th><th>Data available <Info>Share of the window supported by measurements. A proven breach still counts if later data is missing.</Info></th></tr></thead>
      <tbody>{rows.map(v => <tr key={v.id} className={v.changed ? "changed" : ""}><td>{when(v.evaluated_at)}</td><td>{byId.get(v.spec_id)?.version}</td><td><StatusPill k={verdictKey(v.status)}/>{v.changed && <span className="muted small-note"> changed</span>}</td><td>{reasonText(v.reason)}</td><td>{v.detail?.observed_max != null ? num(v.detail.observed_max) + " " + String(byId.get(v.spec_id)?.spec?.unit || "") : "-"}</td><td>{v.detail?.coverage != null ? `${Math.round(v.detail.coverage * 100)}%` : "-"}</td></tr>)}</tbody></table></div>
    {verdicts.length > 8 && <button className="link" onClick={() => setAll(x => !x)}>{all ? "Show fewer" : `Show all ${verdicts.length}`}</button>}
  </Card>;
}
