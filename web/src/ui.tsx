// Small shared building blocks used by every page.
import { useEffect, useState } from "react";
import type { ReactNode } from "react";
import { STATUS } from "./words";
import type { StatusKey } from "./words";

export function StatusPill({ k, large }: { k: StatusKey; large?: boolean }) {
  const s = STATUS[k];
  return <span className={`pill pill-${k}${large ? " pill-lg" : ""}`} title={`${s.tech}: ${s.meaning}`}><span aria-hidden="true">{s.icon}</span> {s.label}</span>;
}

/** A small (?) that explains a term in plain words. */
export function Info({ children }: { children: ReactNode }) {
  const [open, setOpen] = useState(false);
  return <span className="info">
    <button type="button" className="info-btn" aria-label="What does this mean?" aria-expanded={open} onClick={() => setOpen(o => !o)}>?</button>
    {open && <span className="info-pop" role="note">{children}</span>}
  </span>;
}

export function PageHead({ title, lead, children }: { title: string; lead?: ReactNode; children?: ReactNode }) {
  return <div className="page-head"><div><h1>{title}</h1>{lead && <p className="lead">{lead}</p>}</div>{children && <div className="page-actions">{children}</div>}</div>;
}

export function Explainer({ id, title, children }: { id: string; title: string; children: ReactNode }) {
  const key = `dw-explainer-${id}`;
  const [hidden, setHidden] = useState(() => localStorage.getItem(key) === "hidden");
  if (hidden) return <button className="link explainer-show" onClick={() => { localStorage.removeItem(key); setHidden(false); }}>Show the explanation for this page</button>;
  return <div className="explainer" role="note">
    <div className="explainer-icon" aria-hidden="true">i</div>
    <div><strong>{title}</strong><div className="explainer-body">{children}</div></div>
    <button className="link explainer-hide" onClick={() => { localStorage.setItem(key, "hidden"); setHidden(true); }}>Got it, hide</button>
  </div>;
}

export function Empty({ title, children, action }: { title: string; children?: ReactNode; action?: ReactNode }) {
  return <div className="empty-state"><h3>{title}</h3>{children && <p>{children}</p>}{action}</div>;
}

export function ErrorBox({ text, onClose }: { text: string; onClose?: () => void }) {
  if (!text) return null;
  return <div className="alert alert-error" role="alert"><span>{text}</span>{onClose && <button className="link" onClick={onClose}>Dismiss</button>}</div>;
}

export function Toast({ text, onDone }: { text: string; onDone: () => void }) {
  useEffect(() => { if (!text) return; const t = window.setTimeout(onDone, 4500); return () => clearTimeout(t); }, [text, onDone]);
  return text ? <div className="toast" role="status">{text}</div> : null;
}

export function Spinner({ label }: { label: string }) {
  return <p className="loading" role="status"><span className="spinner" aria-hidden="true"/> {label}</p>;
}

export function Card({ title, children, actions, className }: { title?: ReactNode; children: ReactNode; actions?: ReactNode; className?: string }) {
  return <section className={`card ${className || ""}`}>{(title || actions) && <div className="card-head">{title && <h2>{title}</h2>}{actions}</div>}{children}</section>;
}

export const safeUrl = (u: string | null | undefined) => (u && /^https?:\/\//i.test(u) ? u : null);
export function ExtLink({ href, children }: { href: string | null | undefined; children: ReactNode }) {
  const u = safeUrl(href);
  return u ? <a href={u} target="_blank" rel="noreferrer noopener">{children} <span aria-hidden="true">↗</span></a> : <>{children}</>;
}

export function go(path: string) { window.location.hash = path; }
