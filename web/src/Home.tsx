// Home: the one-glance overview and the getting-started checklist.
import { useCallback, useEffect, useState } from "react";
import { api, errorText, post } from "./api";
import type { User } from "./api";
import { ErrorBox, PageHead, Spinner, StatusPill, go } from "./ui";
import { STATUS, ago, reasonText, statusOf, verdictKey } from "./words";
import type { Assumption, StatusKey, Verdict } from "./words";

type Repo = { id: string; adr_count: number };

export function Home({ user }: { user: User }) {
  const [items, setItems] = useState<Assumption[] | null>(null);
  const [alerts, setAlerts] = useState<Verdict[]>([]);
  const [repos, setRepos] = useState<Repo[]>([]);
  const [err, setErr] = useState("");
  const load = useCallback(async () => {
    try {
      const [a, al, r] = await Promise.all([
        api<{ items: Assumption[] }>("/runtime/assumptions"),
        api<{ items: Verdict[] }>("/runtime/alerts"),
        api<{ items: Repo[] }>("/github/repositories"),
      ]);
      setItems(a.items); setAlerts(al.items); setRepos(r.items); setErr("");
    } catch (c) { setErr(errorText(c)); setItems(p => p || []); }
  }, []);
  useEffect(() => { void load(); const t = window.setInterval(() => void load(), 30000); return () => clearInterval(t); }, [load]);

  const hour = new Date().getHours();
  const greet = hour < 12 ? "Good morning" : hour < 17 ? "Good afternoon" : "Good evening";
  if (items === null) return <Spinner label="Loading your overview…"/>;

  const counts: Record<StatusKey, number> = { holding: 0, broken: 0, unsure: 0, waiting: 0, setup: 0 };
  items.forEach(i => { counts[statusOf(i)]++; });
  const steps = [
    { done: repos.length > 0, title: "Connect a GitHub repository", text: "DriftWatch finds the decision records (ADRs) in it.", href: "/decisions", cta: "Connect" },
    { done: items.length > 0, title: "Pick an assumption to watch", text: "Open a decision, let AI find its assumptions, and choose one.", href: "/decisions", cta: "Find assumptions" },
    { done: items.some(i => i.monitoring), title: "Approve a check", text: "Review how the assumption will be measured and switch monitoring on.", href: "/assumptions", cta: "Set up a check" },
  ];
  const allDone = steps.every(s => s.done);
  const byId = (id: string) => items.find(i => i.id === id);
  const order: StatusKey[] = ["broken", "unsure", "waiting", "setup", "holding"];
  const sorted = [...items].sort((a, b) => order.indexOf(statusOf(a)) - order.indexOf(statusOf(b)));

  async function seen(id: string) { try { await post(`/runtime/alerts/${id}/acknowledge`); await load(); } catch (c) { setErr(errorText(c)); } }

  return <>
    <PageHead title={`${greet}, ${user.name.split(" ")[0]}`} lead="Here is the state of the assumptions behind your architecture decisions."/>
    <ErrorBox text={err}/>

    {!allDone && <section className="card onboarding">
      <div className="card-head"><h2>Getting started</h2><span className="muted">{steps.filter(s => s.done).length} of 3 done</span></div>
      <ol className="checklist">{steps.map((s, i) => <li key={i} className={s.done ? "done" : ""}>
        <span className="check-dot" aria-hidden="true">{s.done ? "✓" : i + 1}</span>
        <div><strong>{s.title}</strong><p>{s.text}</p></div>
        {!s.done && <button className="secondary" onClick={() => go(s.href)}>{s.cta} →</button>}
      </li>)}</ol>
    </section>}

    <div className="tiles">
      {(["broken", "unsure", "holding", "setup"] as StatusKey[]).map(k => {
        const n = k === "setup" ? counts.setup + counts.waiting : counts[k];
        return <button key={k} className={`tile tile-${k}`} onClick={() => go(`/assumptions/all/${k}`)}>
          <span className="tile-n">{n}</span><StatusPill k={k}/><span className="tile-text">{k === "setup" ? "Not checked yet" : STATUS[k].meaning.split(".")[0]}</span>
        </button>;
      })}
    </div>

    {alerts.length > 0 && <section className="card">
      <div className="card-head"><h2>Needs your attention</h2><a className="link" href="#/alerts">See all alerts</a></div>
      <ul className="alert-list">{alerts.slice(0, 5).map(a => { const as = byId(a.assumption_id); return <li key={a.id}>
        <StatusPill k={verdictKey(a.status)}/>
        <div><a href={`#/assumptions/${a.assumption_id}`}><strong>{as ? as.text : "An assumption"}</strong></a>
          <p className="muted">{reasonText(a.reason)} · {ago(a.evaluated_at)}</p></div>
        <button className="secondary" onClick={() => seen(a.id)}>Mark as seen</button>
      </li>; })}</ul>
    </section>}

    <section className="card">
      <div className="card-head"><h2>Your assumptions</h2><a className="link" href="#/assumptions">Open the full list</a></div>
      {items.length === 0 ? <div className="empty-state"><h3>Nothing is being watched yet</h3><p>Start by connecting a GitHub repository that contains your decision records.</p><button onClick={() => go("/decisions")}>Go to Decisions</button></div> :
        <div className="a-grid">{sorted.slice(0, 9).map(i => <a key={i.id} className={`a-card a-${statusOf(i)}`} href={`#/assumptions/${i.id}`}>
          <StatusPill k={statusOf(i)}/>
          <p className="a-text">{i.text}</p>
          <span className="muted">{i.service} · {i.environment} · checked {ago(i.latest_verdict?.evaluated_at)}</span>
        </a>)}</div>}
    </section>
  </>;
}
