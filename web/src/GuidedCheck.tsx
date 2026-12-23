import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import { api, errorText } from "./api";
import { Card, ErrorBox, Spinner } from "./ui";
import type { Assumption } from "./words";

type Metric = { name: string; type: string; help: string; labels: string[]; scope: Record<string, string> };
const choices = [
  ["RATE_SUM", "Events per second", "counter"],
  ["ERROR_RATIO", "HTTP 5xx failures (%)", "counter"],
  ["HISTOGRAM_QUANTILE", "Response time percentile", "histogram"],
  ["GAUGE_MAX", "Highest reading across instances", "gauge"],
  ["GAUGE_SUM", "Total across instances", "gauge"],
];
const statusLabel = (m: Metric) => ["status_code", "code", "status"].find(k => m.labels.includes(k));

export function GuidedCheck({ a, busy, save, cancel }: {
  a: Assumption; busy: boolean; save: (spec: Record<string, unknown>, note: string) => void; cancel: () => void;
}) {
  const [metrics, setMetrics] = useState<Metric[] | null>(null);
  const [problem, setProblem] = useState("");
  const [kind, setKind] = useState("");
  const [name, setName] = useState("");
  const [limit, setLimit] = useState("");
  const [unit, setUnit] = useState("");
  const [percentile, setPercentile] = useState("");
  const [op, setOp] = useState("<=");
  const [why, setWhy] = useState("");
  useEffect(() => {
    let current = true;
    api<{items: Metric[]}>(`/runtime/assumptions/${a.id}/measurements`)
      .then(r => { if (current) setMetrics(r.items); })
      .catch(e => { if (current) setProblem(errorText(e)); });
    return () => { current = false; };
  }, [a.id]);
  const errors = kind === "ERROR_RATIO", latency = kind === "HISTOGRAM_QUANTILE";
  const available = (metrics || []).filter(m =>
    m.type === choices.find(c => c[0] === kind)?.[2] &&
    !(m.type === "counter" && m.name.endsWith("_sum")) &&
    (!errors || statusLabel(m)) && (!latency || m.name.endsWith("_seconds")));
  const metric = available.find(m => m.name === name);
  const units = errors ? "%" : latency ? "milliseconds" : kind === "RATE_SUM" ? "events/s" : unit;
  function submit(e: FormEvent) {
    e.preventDefault();
    if (!metric || !limit || !why.trim() || !units.trim()) return;
    save({
      metric: metric.name, scope: metric.scope, aggregation: kind, comparator: op,
      threshold: Number(limit) / (errors ? 100 : latency ? 1000 : 1),
      unit: errors ? "ratio" : latency ? "seconds" : units.trim(),
      ...(latency ? { quantile: Number(percentile) / 100 } : {}),
      ...(errors ? { error_label: statusLabel(metric), error_regex: "5.." } : {}),
      lookback_seconds: 600, step_seconds: 15, rate_window_seconds: 60,
      persistence_seconds: 120, min_coverage: 0.8, max_staleness_seconds: 60,
    }, `Guided setup · ${limit} ${units}. ${why.trim()}`);
  }
  return <Card title="Define a measurable limit">
    <form className="form" onSubmit={submit}>
      <p>Which measurement would give you a reason to revisit <strong>{a.source_title}</strong>?</p>
      <p className="muted">Only measurements recorded for <strong>{a.service}</strong> in <strong>{a.environment}</strong> within the last hour appear here.</p>
      {problem ? <ErrorBox text={problem}/> : !metrics ? <Spinner label="Finding measurements…"/> : <>
        <div className="two-col">
          <label>What matters here?
            <select required value={kind} onChange={e => { setKind(e.target.value); setName(""); setLimit(""); setUnit(""); setWhy(""); }}>
              <option value="">Choose a quantity</option>
              {choices.map(([v,l]) => <option key={v} value={v}>{l}</option>)}
            </select>
          </label>
          {!!available.length && <label>Which measurement?
            <select required value={name} onChange={e => { setName(e.target.value); setWhy(""); }}>
              <option value="">Choose a metric</option>
              {available.map(m => <option key={m.name} value={m.name}>{m.name}</option>)}
            </select>
          </label>}
        </div>
        {kind && !available.length && <div className="alert alert-warn">
          No matching measurement. {latency ? "Instrument a response duration histogram in seconds." :
          errors ? "Expose a request counter with a status_code, status or code label." :
          kind === "RATE_SUM" ? "Expose a counter for the events in your assumption." : "Expose a gauge for this quantity."}
          {" "}Verify the service and environment labels before retrying.
        </div>}
        {metric && <>
          <div className="measurement-info"><strong>{metric.name}</strong> · {metric.help || metric.type}
            <p>This measures the whole service. If the decision concerns a specific route, operation or comparison, use a narrower check or collect the missing evidence.</p>
          </div>
          <div className="two-col">
            {latency && <label>Percentile<select required value={percentile} onChange={e => setPercentile(e.target.value)}>
              <option value="">Choose a percentile</option>
              {["50","90","95","99"].map(n => <option key={n} value={n}>p{n}</option>)}
            </select></label>}
            {kind.startsWith("GAUGE") && <label>Unit recorded by this metric<input required maxLength={40} value={unit} onChange={e => setUnit(e.target.value)}/></label>}
            <label>The reading must stay<select value={op} onChange={e => setOp(e.target.value)}>
              <option value="<=">At or below</option><option value="<">Below</option>
              <option value=">=">At or above</option><option value=">">Above</option>
            </select></label>
            <label>Limit ({units || "metric units"})<input type="number" step="any" required min={kind.startsWith("GAUGE") ? undefined : 0} max={errors ? 100 : undefined} value={limit} onChange={e => setLimit(e.target.value)}/></label>
          </div>
          <label>Why this metric and limit?
            <textarea required rows={2} maxLength={1200} value={why} onChange={e => setWhy(e.target.value)} placeholder="Cite a capacity test, team decision or service objective."/>
          </label>
          <p className="muted">A breach must persist for 2 minutes within the last 10 minutes. Review these settings before approval.</p>
        </>}
      </>}
      <div className="row"><button disabled={busy || !metric || !why.trim() || !units.trim()}>Review this check</button>
        <button type="button" className="secondary" onClick={cancel} disabled={busy}>Cancel</button></div>
    </form>
  </Card>;
}
