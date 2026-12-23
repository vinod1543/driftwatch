import { Suspense, lazy, useCallback, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import "./app.css";
import { SIGNED_OUT_EVENT, api, post } from "./api";
import type { User } from "./api";
import { Landing } from "./Landing";
import { SignIn, Setup } from "./Auth";
import { Home } from "./Home";
import { Decisions } from "./Decisions";
import { AssumptionList, AssumptionPage } from "./Assumptions";
import { Alerts } from "./Alerts";
import { Help } from "./Help";
import { Settings } from "./Settings";
import { Spinner, go } from "./ui";

const Research = lazy(() => import("./Research"));

function useRoute(): string[] {
  const read = () => (window.location.hash.replace(/^#\/?/, "") || "").split("/").filter(Boolean);
  const [route, setRoute] = useState(read);
  useEffect(() => { const f = () => { setRoute(read()); window.scrollTo(0, 0); }; window.addEventListener("hashchange", f); return () => window.removeEventListener("hashchange", f); }, []);
  return route;
}

const NAV: [string, string, string][] = [
  ["home", "Home", "⌂"],
  ["decisions", "Decisions", "▤"],
  ["assumptions", "Assumptions", "◎"],
  ["alerts", "Alerts", "!"],
  ["help", "Help & guide", "?"],
  ["settings", "Settings", "⚙"],
];

function App() {
  const route = useRoute();
  const [auth, setAuth] = useState<{ loading: boolean; user: User | null; setupRequired: boolean }>({ loading: true, user: null, setupRequired: false });
  const [alertCount, setAlertCount] = useState(0);
  const [menuOpen, setMenuOpen] = useState(false);

  const check = useCallback(async () => {
    try {
      const s = await api<{ setup_required: boolean; user: User | null }>("/auth/status");
      setAuth({ loading: false, user: s.user, setupRequired: s.setup_required });
    } catch { setAuth({ loading: false, user: null, setupRequired: false }); }
  }, []);
  useEffect(() => { void check(); }, [check]);
  useEffect(() => {
    const out = () => setAuth(a => ({ ...a, user: null }));
    window.addEventListener(SIGNED_OUT_EVENT, out);
    return () => window.removeEventListener(SIGNED_OUT_EVENT, out);
  }, []);
  const refreshAlerts = useCallback(async () => {
    try { const r = await api<{ items: unknown[] }>("/runtime/alerts"); setAlertCount(r.items.length); } catch { /* shown on pages */ }
  }, []);
  useEffect(() => {
    if (!auth.user) return;
    void refreshAlerts();
    const t = window.setInterval(() => void refreshAlerts(), 30000);
    return () => clearInterval(t);
  }, [auth.user, refreshAlerts]);
  useEffect(() => { setMenuOpen(false); }, [route.join("/")]);

  if (auth.loading) return <div className="center-page"><Spinner label="Loading DriftWatch…"/></div>;

  const page = route[0] || "";
  if (!auth.user) {
    const signedIn = (u: User) => { setAuth({ loading: false, user: u, setupRequired: false }); go("/home"); };
    if (page === "setup" && auth.setupRequired) return <Setup onSignedIn={signedIn}/>;
    if (page === "signin" || (page && page !== "setup")) return auth.setupRequired ? <Setup onSignedIn={signedIn}/> : <SignIn onSignedIn={signedIn}/>;
    return <Landing setupRequired={auth.setupRequired}/>;
  }
  if (!page || page === "signin" || page === "setup") { go("/home"); return null; }

  async function signOut() { await post("/auth/logout").catch(() => undefined); setAuth(a => ({ ...a, user: null })); go("/"); }
  const user = auth.user;
  let body: React.ReactNode;
  switch (page) {
    case "home": body = <Home user={user}/>; break;
    case "decisions": body = <Decisions user={user}/>; break;
    case "assumptions": body = route[1] && route[1] !== "all" ? <AssumptionPage key={route[1]} id={route[1]} user={user} onChange={refreshAlerts}/> : <AssumptionList filter={route[2] || ""}/>; break;
    case "alerts": body = <Alerts onChange={refreshAlerts}/>; break;
    case "help": body = <Help/>; break;
    case "settings": body = <Settings user={user}/>; break;
    case "research": body = <Suspense fallback={<Spinner label="Loading research tools…"/>}><Research/></Suspense>; break;
    default: body = <div className="card"><h1>Page not found</h1><p><a href="#/home">Go to Home</a></p></div>;
  }
  return <div className="app">
    <aside className={`sidebar ${menuOpen ? "open" : ""}`}>
      <a className="brand" href="#/home"><span className="brand-mark">D</span> DriftWatch</a>
      <nav aria-label="Main">
        {NAV.map(([id, label, icon]) => <a key={id} href={`#/${id}`} aria-current={page === id ? "page" : undefined}>
          <span className="nav-icon" aria-hidden="true">{icon}</span>{label}{id === "alerts" && alertCount > 0 && <span className="badge" aria-label={`${alertCount} new`}>{alertCount}</span>}
        </a>)}
      </nav>
      <div className="sidebar-user">
        <div className="avatar" aria-hidden="true">{user.name.slice(0, 1).toUpperCase()}</div>
        <div><strong>{user.name}</strong><span>{user.email}</span></div>
        <button className="link" onClick={signOut}>Sign out</button>
      </div>
    </aside>
    <div className="main-col">
      <div className="topbar"><button className="menu-btn" aria-label="Open menu" aria-expanded={menuOpen} onClick={() => setMenuOpen(o => !o)}>☰</button><span className="topbar-brand">DriftWatch</span></div>
      <main>{body}</main>
    </div>
  </div>;
}

createRoot(document.getElementById("root")!).render(<App/>);
