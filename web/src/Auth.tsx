// Sign-in and first-time account creation.
import { useState } from "react";
import type { FormEvent } from "react";
import { errorText, post } from "./api";
import type { User } from "./api";
import { ErrorBox } from "./ui";

function AuthFrame({ title, lead, children }: { title: string; lead: string; children: React.ReactNode }) {
  return <div className="auth-page">
    <a className="brand-dark auth-brand" href="#/"><span className="brand-mark">D</span> DriftWatch</a>
    <div className="auth-card"><h1>{title}</h1><p className="lead">{lead}</p>{children}</div>
    <a className="link auth-back" href="#/">← Back to the home page</a>
  </div>;
}

export function SignIn({ onSignedIn }: { onSignedIn: (u: User) => void }) {
  const [email, setEmail] = useState(""); const [password, setPassword] = useState("");
  const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);
  async function submit(e: FormEvent) {
    e.preventDefault(); setBusy(true); setErr("");
    try { const r = await post<{ user: User }>("/auth/login", { email, password }); onSignedIn(r.user); }
    catch (c) { setErr(errorText(c)); } finally { setBusy(false); }
  }
  return <AuthFrame title="Sign in" lead="Welcome back. Sign in to see the state of your decisions.">
    <form className="form" onSubmit={submit}>
      <label>Email<input type="email" autoComplete="username" required value={email} onChange={e => setEmail(e.target.value)} autoFocus/></label>
      <label>Password<input type="password" autoComplete="current-password" required value={password} onChange={e => setPassword(e.target.value)}/></label>
      <ErrorBox text={err}/>
      <button className="btn-block" disabled={busy}>{busy ? "Signing in…" : "Sign in"}</button>
      <p className="hint">Forgot your password? Ask a teammate to sign in and add you again under Settings → Team.</p>
    </form>
  </AuthFrame>;
}

export function Setup({ onSignedIn }: { onSignedIn: (u: User) => void }) {
  const [f, setF] = useState({ name: "", email: "", password: "", confirm: "" });
  const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);
  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });
  async function submit(e: FormEvent) {
    e.preventDefault(); setErr("");
    if (f.password !== f.confirm) { setErr("The two passwords do not match."); return; }
    setBusy(true);
    try { const r = await post<{ user: User }>("/auth/setup", { name: f.name, email: f.email, password: f.password }); onSignedIn(r.user); }
    catch (c) { setErr(errorText(c)); } finally { setBusy(false); }
  }
  return <AuthFrame title="Create your account" lead="This is the first time DriftWatch is opened. Create the owner account; you can add teammates later.">
    <form className="form" onSubmit={submit}>
      <label>Your name<input required maxLength={100} autoComplete="name" value={f.name} onChange={set("name")} autoFocus/></label>
      <label>Work email<input type="email" required autoComplete="username" value={f.email} onChange={set("email")}/></label>
      <label>Password <span className="hint">(at least 8 characters)</span><input type="password" required minLength={8} autoComplete="new-password" value={f.password} onChange={set("password")}/></label>
      <label>Type the password again<input type="password" required minLength={8} autoComplete="new-password" value={f.confirm} onChange={set("confirm")}/></label>
      <ErrorBox text={err}/>
      <button className="btn-block" disabled={busy}>{busy ? "Creating…" : "Create account and continue"}</button>
    </form>
  </AuthFrame>;
}
