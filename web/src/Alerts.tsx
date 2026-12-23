// Alerts: every time an answer changed, newest first.
import { useCallback, useEffect, useState } from "react";
import { api, errorText, post } from "./api";
import { Empty, ErrorBox, Explainer, PageHead, Spinner, StatusPill } from "./ui";
import { STATUS, reasonText, verdictKey, when } from "./words";
import type { Assumption, Verdict } from "./words";

export function Alerts({ onChange }: { onChange: () => void }) {
  const [items, setItems] = useState<Verdict[] | null>(null);
  const [names, setNames] = useState<Record<string, Assumption>>({});
  const [all, setAll] = useState(false);
  const [err, setErr] = useState("");
  const load = useCallback(async () => {
    try {
      const [al, as] = await Promise.all([api<{ items: Verdict[] }>(`/runtime/alerts${all ? "?include_acknowledged=true" : ""}`), api<{ items: Assumption[] }>("/runtime/assumptions")]);
      setItems(al.items); setNames(Object.fromEntries(as.items.map(a => [a.id, a]))); setErr("");
    } catch (c) { setErr(errorText(c)); setItems(p => p || []); }
  }, [all]);
  useEffect(() => { void load(); }, [load]);
  async function seen(ids: string[]) {
    try { for (const id of ids) await post(`/runtime/alerts/${id}/acknowledge`); await load(); onChange(); } catch (c) { setErr(errorText(c)); }
  }
  const unseen = (items || []).filter(a => !a.acknowledged);
  return <>
    <PageHead title="Alerts" lead="Every time an assumption's answer changed.">
      {unseen.length > 1 && <button className="secondary" onClick={() => seen(unseen.map(a => a.id))}>Mark all as seen</button>}
    </PageHead>
    <Explainer id="alerts" title="About alerts">
      <p>DriftWatch creates an alert whenever an answer <strong>changes</strong>, for example from “Still true” to “Broken”. “Mark as seen” only hides the alert; it does not change the check or the answer.</p>
    </Explainer>
    <ErrorBox text={err}/>
    <label className="checkbox"><input type="checkbox" checked={all} onChange={e => setAll(e.target.checked)}/> Also show alerts already marked as seen</label>
    {items === null ? <Spinner label="Loading alerts…"/> : items.length === 0 ? <Empty title="No new alerts">You're all caught up. New changes will appear here.</Empty> :
      <ul className="alert-list card">{items.map(a => { const as = names[a.assumption_id]; const k = verdictKey(a.status); return <li key={a.id} className={a.acknowledged ? "seen" : ""}>
        <StatusPill k={k}/>
        <div>
          <a href={`#/assumptions/${a.assumption_id}`}><strong>{as ? as.text : "An assumption"}</strong></a>
          <p>Changed from <strong>{a.previous_status ? STATUS[verdictKey(a.previous_status)].label : "no answer yet"}</strong> to <strong>{STATUS[k].label}</strong>. {reasonText(a.reason)}</p>
          <p className="muted">{when(a.evaluated_at)}{as && <> · {as.service} in {as.environment}{as.approved_spec_id !== a.spec_id && " · Earlier check version"}</>}</p>
        </div>
        {!a.acknowledged ? <button className="secondary" onClick={() => seen([a.id])}>Mark as seen</button> : <span className="muted">Seen</span>}
      </li>; })}</ul>}
  </>;
}
