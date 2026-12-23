// Decisions: connect a repository → open a decision record → pick assumptions to watch.
import { useCallback, useEffect, useState } from "react";
import type { FormEvent } from "react";
import { api, errorText, post } from "./api";
import type { User } from "./api";
import { Card, Empty, ErrorBox, Explainer, ExtLink, Info, PageHead, Spinner, safeUrl } from "./ui";
import { FAMILY, SOURCE, ago } from "./words";
import type { Assumption } from "./words";

type Repo = { id: string; owner: string; name: string; default_branch: string | null; last_commit: string | null; last_synced_at: string | null; last_error: string | null; url: string; adr_count: number; changed_count: number };
type Adr = { id: string; path: string; commit: string; change: "NEW" | "CHANGED" | "UNCHANGED" | "DELETED"; synced_at: string | null; url: string };
type Extracted = { quote: string; paraphrase: string; evidence_source: string; runtime_family: string | null; quantitative: boolean; quote_verified: boolean; line: number | null; source_url: string | null };
type Extraction = { document: { path: string; commit: string; url: string }; title: string; model: string; assumptions: Extracted[] };
type Inferred = { statement: string; anchor_quote: string; anchor_verified: boolean; runtime_family: string | null; rationale: string; line: number | null; source_url: string | null };
type Inference = { document: { path: string; commit: string; url: string }; title: string; model: string; inferred: Inferred[] };

const CHANGE: Record<string, [string, string]> = {
  NEW: ["New since the last sync", "tag-new"], CHANGED: ["Changed since the last sync", "tag-new"],
  UNCHANGED: ["No changes", "tag-plain"], DELETED: ["Removed from the repository", "tag-gone"],
};
export function docName(path: string): string {
  const file = path.split("/").pop() || path;
  const m = file.match(/^(adr|ADR)[-_ ]?0*(\d+)[-_ ]?(.*)\.(md|markdown|txt)$/);
  if (m) return `ADR ${m[2]}${m[3] ? ": " + m[3].replace(/[-_]+/g, " ") : ""}`;
  return file.replace(/\.(md|markdown)$/i, "").replace(/[-_]+/g, " ");
}

export function Decisions({ user }: { user: User }) {
  const [repos, setRepos] = useState<Repo[] | null>(null);
  const [repoId, setRepoId] = useState("");
  const [adrs, setAdrs] = useState<Adr[] | null>(null);
  const [doc, setDoc] = useState<Adr | null>(null);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState("");
  const [err, setErr] = useState("");
  const [services, setServices] = useState<string[]>([]);

  const loadRepos = useCallback(async () => {
    try { const r = await api<{ items: Repo[] }>("/github/repositories"); setRepos(r.items); setRepoId(p => p || r.items[0]?.id || ""); }
    catch (c) { setErr(errorText(c)); setRepos(p => p || []); }
  }, []);
  useEffect(() => { void loadRepos(); api<{ items: Assumption[] }>("/runtime/assumptions").then(r => setServices([...new Set(r.items.map(i => i.service))])).catch(() => undefined); }, [loadRepos]);
  useEffect(() => {
    if (!repoId) { setAdrs(null); return; }
    setAdrs(null); setDoc(null);
    api<{ items: Adr[] }>(`/github/repositories/${repoId}/adrs`).then(r => setAdrs(r.items)).catch(c => { setErr(errorText(c)); setAdrs([]); });
  }, [repoId]);

  async function connect(e: FormEvent) {
    e.preventDefault(); setBusy("connect"); setErr("");
    try { const r = await post<Repo>("/github/repositories", { repository: input.trim() }); setInput(""); await loadRepos(); setRepoId(r.id); }
    catch (c) { setErr(errorText(c)); } finally { setBusy(""); }
  }
  async function sync(id: string) {
    setBusy("sync"); setErr("");
    try { await post(`/github/repositories/${id}/sync`); await loadRepos(); const r = await api<{ items: Adr[] }>(`/github/repositories/${id}/adrs`); setAdrs(r.items); }
    catch (c) { setErr(errorText(c)); } finally { setBusy(""); }
  }
  const repo = repos?.find(r => r.id === repoId);

  return <>
    <PageHead title="Decisions" lead="Your architecture decision records and the assumptions inside them."/>
    <Explainer id="decisions" title="What happens on this page">
      <p>An <strong>Architecture Decision Record (ADR)</strong> is a short document where a team writes down a technical choice and why it made it. Every decision rests on <strong>assumptions</strong>, for example “traffic will stay under 100 requests per second”.</p>
      <p>Here you (1) connect the GitHub repository that holds your ADRs, (2) open a decision, and (3) pick the assumptions you want DriftWatch to keep checking. DriftWatch only <em>reads</em> your repository; it never changes it.</p>
    </Explainer>
    <ErrorBox text={err} onClose={() => setErr("")}/>

    <Card title={<><span className="step-chip">Step 1</span> Your repositories</>}>
      <form className="inline-form" onSubmit={connect}>
        <label className="grow">Connect a GitHub repository <Info>Type it as <code>owner/name</code>, e.g. <code>Abelaa/pcmt</code>, or paste the full GitHub link. Public repositories work straight away.</Info>
          <input required maxLength={300} placeholder="owner/name or https://github.com/owner/name" value={input} onChange={e => setInput(e.target.value)}/></label>
        <button disabled={busy === "connect"}>{busy === "connect" ? "Connecting…" : "Connect"}</button>
      </form>
      {repos === null ? <Spinner label="Loading repositories…"/> : repos.length === 0 ? <p className="muted">No repository connected yet.</p> :
        <div className="repo-list">{repos.map(r => <div key={r.id} className={`repo ${r.id === repoId ? "selected" : ""}`}>
          <button className="repo-main" onClick={() => setRepoId(r.id)} aria-pressed={r.id === repoId}>
            <strong>{r.owner}/{r.name}</strong>
            <span className="muted">{r.adr_count} decision record{r.adr_count === 1 ? "" : "s"} · checked GitHub {ago(r.last_synced_at)}</span>
            {r.changed_count > 0 && <span className="tag tag-new">{r.changed_count} new or changed</span>}
          </button>
          <div className="repo-actions">
            <ExtLink href={r.url}>Open on GitHub</ExtLink>
            <button className="secondary small" disabled={!!busy} onClick={() => sync(r.id)} title="Fetch the latest version of the ADRs from GitHub">{busy === "sync" && r.id === repoId ? "Checking…" : "Check for updates"}</button>
          </div>
          {r.last_error && <p className="alert alert-error">{r.last_error}</p>}
        </div>)}</div>}
    </Card>

    {repo && <Card title={<><span className="step-chip">Step 2</span> Decision records in {repo.owner}/{repo.name}</>}>
      <p className="muted">Open a decision to see the assumptions inside it.</p>
      {adrs === null ? <Spinner label="Loading decision records…"/> : adrs.length === 0 ? <Empty title="No decision records found">DriftWatch looks for files in folders such as <code>docs/adr</code> or <code>doc/arch</code>. Try “Check for updates”.</Empty> :
        <ul className="doc-list">{adrs.map(a => <li key={a.id}>
          <button className={`doc-row ${doc?.id === a.id ? "selected" : ""}`} disabled={a.change === "DELETED"} onClick={() => setDoc(a)}>
            <span className="doc-icon" aria-hidden="true">▤</span>
            <span className="doc-name"><strong>{docName(a.path)}</strong><span className="muted">{a.path}</span></span>
            <span className={`tag ${CHANGE[a.change][1]}`}>{CHANGE[a.change][0]}</span>
            <span className="doc-open">{doc?.id === a.id ? "Open ▾" : "Open ›"}</span>
          </button>
        </li>)}</ul>}
    </Card>}

    {doc && <DocAssumptions key={doc.id} doc={doc} user={user} services={services}/>}
  </>;
}

function DocAssumptions({ doc, user, services }: { doc: Adr; user: User; services: string[] }) {
  const [tab, setTab] = useState<"written" | "hidden">("written");
  const [ex, setEx] = useState<Extraction | null>(null);
  const [inf, setInf] = useState<Inference | null>(null);
  const [err, setErr] = useState("");
  useEffect(() => {
    if (tab === "written" && !ex) post<Extraction>(`/github/adrs/${doc.id}/extract`).then(setEx).catch(c => setErr(errorText(c)));
    if (tab === "hidden" && !inf) post<Inference>(`/github/adrs/${doc.id}/infer`).then(setInf).catch(c => setErr(errorText(c)));
  }, [tab, doc.id, ex, inf]);
  const verified = ex?.assumptions.filter(a => a.quote_verified) || [];
  const unverified = ex?.assumptions.filter(a => !a.quote_verified) || [];
  return <Card title={<><span className="step-chip">Step 3</span> Assumptions in {docName(doc.path)}</>} actions={<ExtLink href={doc.url}>Read the full decision</ExtLink>}>
    <div className="tabs" role="tablist">
      <button role="tab" aria-selected={tab === "written"} className={tab === "written" ? "active" : ""} onClick={() => setTab("written")}>Written in the decision</button>
      <button role="tab" aria-selected={tab === "hidden"} className={tab === "hidden" ? "active" : ""} onClick={() => setTab("hidden")}>Hidden assumptions (AI-spotted)</button>
    </div>
    <ErrorBox text={err} onClose={() => setErr("")}/>
    {tab === "written" && (!ex ? !err && <Spinner label="AI is reading the decision… this can take up to a minute."/> : <>
      <p className="muted">AI found these sentences that state an assumption. Each one is an <strong>exact quote</strong>, double-checked against the document. {ex.model && <>Read by <code>{ex.model}</code>.</>}</p>
      {verified.length === 0 && <Empty title="No assumptions found in this decision">Try the “Hidden assumptions” tab.</Empty>}
      {verified.map((a, i) => <CandidateCard key={i} quote={a.quote} plain={a.paraphrase} source={a.evidence_source} family={a.runtime_family} line={a.line} url={a.source_url} verified title={ex.title || docName(doc.path)} user={user} services={services} kind="written"/>)}
      {unverified.length > 0 && <details className="muted-details"><summary>{unverified.length} suggestion{unverified.length > 1 ? "s" : ""} rejected because the passage could not be verified</summary>
        <ul>{unverified.map((a, i) => <li key={i}>“{a.quote}”</li>)}</ul></details>}
    </>)}
    {tab === "hidden" && (!inf ? !err && <Spinner label="AI is looking for hidden assumptions… this can take up to a minute."/> : <>
      <p className="muted">These are <strong>not written</strong> in the decision, but the decision only makes sense if they are true. Each is tied to a real passage so you can judge it. Treat them as suggestions.</p>
      {inf.inferred.length === 0 && <Empty title="No hidden assumptions suggested for this decision"/>}
      {inf.inferred.map((a, i) => <CandidateCard key={i} quote={a.anchor_quote} plain={a.statement} why={a.rationale} family={a.runtime_family} source={a.runtime_family ? "RUNTIME" : ""} line={a.line} url={a.source_url} verified={a.anchor_verified} title={(inf.title || docName(doc.path)) + " (hidden assumption)"} user={user} services={services} kind="hidden"/>)}
    </>)}
  </Card>;
}

function CandidateCard(p: { quote: string; plain: string; why?: string; source: string; family: string | null; line: number | null; url: string | null; verified: boolean; title: string; user: User; services: string[]; kind: "written" | "hidden" }) {
  const [open, setOpen] = useState(false);
  const [f, setF] = useState({ text: p.kind === "hidden" ? p.plain : p.quote, service: "", environment: "prod", context: "" });
  const [busy, setBusy] = useState(false); const [err, setErr] = useState(""); const [created, setCreated] = useState("");
  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });
  const [evidence, setEvidence] = useState("");
  const live = p.source === "RUNTIME" && !!p.family && Object.hasOwn(FAMILY, p.family);
  const needsReview = !live && (p.source === "RUNTIME" || !Object.hasOwn(SOURCE, p.source) || !!p.family);
  const listId = `svc-${Math.random().toString(36).slice(2, 7)}`;
  async function submit(e: FormEvent) {
    e.preventDefault(); setBusy(true); setErr("");
    try {
      const rationale = p.kind === "hidden"
        ? `Hidden (AI-inferred) assumption confirmed by ${p.user.name}. Based on line ${p.line ?? "?"}: "${p.quote}". ${f.context}`.trim()
        : f.context;
      const context = needsReview ? `Evidence selected manually after incomplete AI classification: ${evidence}. ${rationale}`.trim() : rationale;
      const body: Record<string, string> = { text: f.text.trim(), source_title: p.title, service: f.service.trim(), environment: f.environment.trim(), context };
      if (safeUrl(p.url)) body.source_url = p.url as string;
      const a = await post<Assumption>("/runtime/assumptions", body);
      setCreated(a.id); setOpen(false);
    } catch (c) { setErr(errorText(c)); } finally { setBusy(false); }
  }
  return <article className="candidate">
    <div className="candidate-tags">
      {p.kind === "hidden" && <span className="tag tag-new">Hidden assumption</span>}
      <span className={`tag ${live ? "tag-live" : "tag-plain"}`}>{needsReview ? "Evidence needs review" : live ? "Suggested for live monitoring" : SOURCE[p.source]}</span>
      {live && p.family && <span className="tag tag-plain">{FAMILY[p.family]}</span>}
    </div>
    {p.kind === "written" ? <>
      <blockquote>“{p.quote}”</blockquote>
      {p.plain && <p><span className="muted">In plain words:</span> {p.plain}</p>}
    </> : <>
      <p className="candidate-statement">{p.plain}</p>
      <p className="muted">Based on this passage:</p><blockquote>“{p.quote}”</blockquote>
      {p.why && <p className="muted">Why: {p.why}</p>}
    </>}
    <p className="candidate-meta">{p.verified ? <span className="ok">✓ Passage matches after normalizing case and formatting</span> : <span className="bad">✕ Passage could not be verified, so it can't be tracked</span>}
      {p.line != null && <> · <ExtLink href={p.url}>see line {p.line} on GitHub</ExtLink></>}</p>
    {created ? <div className="alert alert-success">Added to your assumptions. <a href={`#/assumptions/${created}`}>Next: set up how to check it →</a></div> :
      p.verified && <>
        {!open && <button className={live ? "" : "secondary"} onClick={() => setOpen(true)}>Watch this assumption</button>}
        {open && <form className="form watch-form" onSubmit={submit}>
          {needsReview && <label>What evidence would test this assumption?
            <span className="hint">The AI returned an incomplete or inconsistent category. Check the original passage before choosing.</span>
            <select required value={evidence} onChange={e => setEvidence(e.target.value)}>
              <option value="">Choose an evidence source</option>
              {Object.entries(SOURCE).map(([value, name]) => <option key={value} value={value}>{name}</option>)}
              <option value="UNRESOLVED">Unsure, save for further review</option>
            </select>
          </label>}
          {!live && (!needsReview || (evidence && evidence !== "RUNTIME")) && <p className="alert alert-warn">This may need other evidence. You can save it for your records and review it before setting up a check.</p>}
          {p.kind === "hidden" && <label>Assumption (you can reword it)<textarea rows={2} required maxLength={4000} value={f.text} onChange={set("text")}/></label>}
          <div className="two-col">
            <label>Which service does it apply to? <Info>The service name as it appears in your monitoring (Prometheus), e.g. <code>front-end</code> or <code>catalogue</code>.</Info>
              <input list={listId} required pattern="[A-Za-z0-9_.:\-]+" title="Letters, numbers and _ . : - only" placeholder="e.g. front-end" value={f.service} onChange={set("service")}/>
              <datalist id={listId}>{[...new Set([...p.services, "front-end", "catalogue", "orders", "carts", "payment", "user"])].map(s => <option key={s} value={s}/>)}</datalist></label>
            <label>Which environment? <Info>Where the service runs: usually <code>prod</code> (production, the live system) or <code>staging</code> (a test copy).</Info>
              <input required pattern="[A-Za-z0-9_.:\-]+" title="Letters, numbers and _ . : - only" value={f.environment} onChange={set("environment")}/></label>
          </div>
          <label>Anything the AI should know? <span className="hint">(optional)</span><textarea rows={2} maxLength={3000} placeholder="e.g. 'requests' means page views on the shop front-end" value={f.context} onChange={set("context")}/></label>
          <ErrorBox text={err}/>
          <div className="row"><button disabled={busy}>{busy ? "Adding…" : "Add to my assumptions"}</button><button type="button" className="secondary" onClick={() => setOpen(false)}>Cancel</button></div>
        </form>}
      </>}
  </article>;
}
