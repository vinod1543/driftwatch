// Settings: your account, your team, and what DriftWatch shares with AI.
import { useCallback, useEffect, useState } from "react";
import type { FormEvent } from "react";
import { api, errorText, post } from "./api";
import type { User } from "./api";
import { Card, ErrorBox, PageHead, Toast } from "./ui";
import { ago } from "./words";

type Privacy = { private_mode: boolean; llm_providers: { name: string; model?: string }[]; sent_to_llm: string[]; never_sent_to_llm: string[]; access: string };

export function Settings({ user }: { user: User }) {
  const [toast, setToast] = useState("");
  const done = useCallback(() => setToast(""), []);
  return <>
    <PageHead title="Settings" lead="Your account, your team, and privacy."/>
    <Toast text={toast} onDone={done}/>
    <Account user={user} onSaved={() => setToast("Password changed.")}/>
    <Team onAdded={n => setToast(`${n} can now sign in.`)}/>
    <PrivacyCard/>
    <Card title="Advanced">
      <p className="muted">The research tools used for the evaluation in the paper (local Git imports, source review). Most people never need them.</p>
      <a className="link" href="#/research">Open research tools →</a>
    </Card>
  </>;
}

function Account({ user, onSaved }: { user: User; onSaved: () => void }) {
  const [f, setF] = useState({ current: "", next: "", confirm: "" });
  const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);
  async function submit(e: FormEvent) {
    e.preventDefault(); setErr("");
    if (f.next !== f.confirm) { setErr("The two new passwords do not match."); return; }
    setBusy(true);
    try { await post("/auth/password", { current_password: f.current, new_password: f.next }); setF({ current: "", next: "", confirm: "" }); onSaved(); }
    catch (c) { setErr(errorText(c)); } finally { setBusy(false); }
  }
  return <Card title="Your account">
    <dl className="evidence"><div><dt>Name</dt><dd>{user.name}</dd></div><div><dt>Email</dt><dd>{user.email}</dd></div></dl>
    <details className="tech"><summary>Change password</summary>
      <form className="form narrow" onSubmit={submit}>
        <label>Current password<input type="password" required autoComplete="current-password" value={f.current} onChange={e => setF({ ...f, current: e.target.value })}/></label>
        <label>New password <span className="hint">(at least 8 characters)</span><input type="password" required minLength={8} autoComplete="new-password" value={f.next} onChange={e => setF({ ...f, next: e.target.value })}/></label>
        <label>New password again<input type="password" required minLength={8} autoComplete="new-password" value={f.confirm} onChange={e => setF({ ...f, confirm: e.target.value })}/></label>
        <ErrorBox text={err}/><button disabled={busy}>{busy ? "Saving…" : "Change password"}</button>
        <p className="hint">Other browsers signed in to your account will be signed out.</p>
      </form>
    </details>
  </Card>;
}

function Team({ onAdded }: { onAdded: (name: string) => void }) {
  const [users, setUsers] = useState<User[]>([]);
  const [f, setF] = useState({ name: "", email: "", password: "" });
  const [open, setOpen] = useState(false); const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);
  const load = useCallback(() => api<{ items: User[] }>("/auth/users").then(r => setUsers(r.items)).catch(c => setErr(errorText(c))), []);
  useEffect(() => { void load(); }, [load]);
  async function submit(e: FormEvent) {
    e.preventDefault(); setBusy(true); setErr("");
    try { await post("/auth/users", f); onAdded(f.name); setF({ name: "", email: "", password: "" }); setOpen(false); await load(); }
    catch (c) { setErr(errorText(c)); } finally { setBusy(false); }
  }
  return <Card title="Team" actions={<button className="secondary small" onClick={() => setOpen(o => !o)}>{open ? "Cancel" : "+ Add a teammate"}</button>}>
    <p className="muted">Everyone on the team sees the same decisions and assumptions.</p>
    {open && <form className="form narrow" onSubmit={submit}>
      <label>Name<input required maxLength={100} value={f.name} onChange={e => setF({ ...f, name: e.target.value })}/></label>
      <label>Email<input type="email" required value={f.email} onChange={e => setF({ ...f, email: e.target.value })}/></label>
      <label>Starting password <span className="hint">(share it privately; they can change it later)</span><input type="text" required minLength={8} autoComplete="off" value={f.password} onChange={e => setF({ ...f, password: e.target.value })}/></label>
      <ErrorBox text={err}/><button disabled={busy}>{busy ? "Adding…" : "Add teammate"}</button>
    </form>}
    <ul className="people">{users.map(u => <li key={u.id}><span className="avatar" aria-hidden="true">{u.name.slice(0, 1).toUpperCase()}</span><div><strong>{u.name}</strong><span className="muted">{u.email} · joined {ago(u.created_at)}</span></div></li>)}</ul>
  </Card>;
}

function PrivacyCard() {
  const [p, setP] = useState<Privacy | null>(null); const [err, setErr] = useState("");
  useEffect(() => { api<Privacy>("/runtime/privacy").then(setP).catch(c => setErr(errorText(c))); }, []);
  return <Card title="AI and privacy">
    <ErrorBox text={err}/>
    {p && <>
      <p>{p.private_mode ? <span className="tag tag-live">Private mode: AI runs only on this computer</span> : <>AI services used, in order (if one fails, the next is tried): <strong>{p.llm_providers.map(x => x.name).join(" → ") || "none configured"}</strong></>}</p>
      <div className="two-col">
        <div><h3>Sent to AI</h3><ul>{p.sent_to_llm.map((x, i) => <li key={i}>{x}</li>)}</ul></div>
        <div><h3>Never sent to AI</h3><ul className="never">{p.never_sent_to_llm.map((x, i) => <li key={i}>✓ {x}</li>)}</ul></div>
      </div>
    </>}
  </Card>;
}
