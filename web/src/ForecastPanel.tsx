import { useState } from "react";
import { Card } from "./ui";
import { num, reasonText, when } from "./words";
import type { Forecast, Spec, Verdict } from "./words";
import "./forecast.css";

// The example is independent of the selected rule and never leaves the browser.
function example(rate: number): Forecast {
  const eta = rate ? 15 / rate : null;
  return {
    status: eta === null ? "STABLE" : "TRENDING_TO_BREACH",
    days_examined: 7, horizon_days: 30, slope_per_day: rate, latest_fitted: 85,
    r2: rate ? 1 : 0, eta_days: eta,
    daily: Array.from({length: 7}, (_, day) => ({day, value: 85 - (6 - day) * rate})),
  };
}

function unavailable(v: Verdict | null, f?: Forecast) {
  if (!v) return "Waiting for the first result. Use Check now to run the approved check.";
  if (v.status === "CONTRADICTED") return "This check already crossed its limit. Forecasting resumes once the check is supported again.";
  if (v.status !== "SUPPORTED") return reasonText(v.reason) + " Forecasting resumes when the check returns Still true.";
  if (f?.status === "NO_TREND_DATA") return "The current check passed, but Prometheus could not return the longer history. Try Check now again later.";
  if (f?.status === "INSUFFICIENT_HISTORY") return `Collecting history · ${f.days_with_data ?? 0} of 5 days needed. DriftWatch looks for hourly readings over the last ${f.days_examined} days.`;
  if (!f) return "No forecast was saved with this result. Use Check now for a fresh assessment.";
  return null;
}

function TrendChart({f, limit, unit, lower}: {f: Forecast; limit: number; unit: string; lower: boolean}) {
  const points = f.daily ?? [];
  if (!points.length) return null;
  const last = points[points.length - 1];
  const slope = f.slope_per_day;
  const fit = f.latest_fitted;
  const warning = f.status === "TRENDING_TO_BREACH";
  const showFit = slope != null && fit != null && (warning || (f.r2 ?? 0) >= 0.5 || slope === 0);
  const ahead = showFit ? Math.min(f.horizon_days, Math.max(4, Math.ceil(f.eta_days ?? 7))) : 0;
  const end = showFit ? fit + ahead * slope : last.value;
  const values = [...points.map(p => p.value), limit, end, fit ?? last.value];
  const high = Math.max(...values), low = Math.min(...values);
  const padding = (high - low || Math.abs(high) || 1) * 0.18;
  const x = (d: number) => 3 + 94 * (d - points[0].day) / (last.day - points[0].day + ahead || 1);
  const y = (v: number) => 100 * (high + padding - v) / (high - low + padding * 2);
  const label = lower ? "Daily lows" : "Daily peaks";
  return <figure className="fc-chart">
    <figcaption><span>{label} ({unit})</span>{showFit && <span>Projection</span>}<b>Limit {num(limit)}</b></figcaption>
    <div className="fc-plot">
      <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
        {showFit && <rect x={x(last.day)} width={100-x(last.day)} height="100" fill="var(--wait-bg)" opacity=".65"/>}
        <line x1="0" x2="100" y1={y(limit)} y2={y(limit)} stroke="var(--bad)" strokeDasharray="4 4"/>
        {points.slice(1).map((p,i) => p.day === points[i].day + 1 &&
          <line key={p.day} x1={x(points[i].day)} y1={y(points[i].value)} x2={x(p.day)} y2={y(p.value)} stroke="var(--brand)" strokeWidth="2.5"/>)}
        {showFit && <line x1={x(last.day)} y1={y(fit)} x2={x(last.day+ahead)} y2={y(end)} stroke="var(--wait)" strokeWidth="2.5" strokeDasharray="6 4"/>}
      </svg>
      {[high, (high+low)/2, low].filter((v,i,a) => a.indexOf(v) === i).map(v =>
        <small key={v} style={{top:y(v)+"%"}}>{num(v)}</small>)}
      {points.map(p => <i key={p.day} title={`Day ${p.day+1} · ${num(p.value)} ${unit}`} style={{left:x(p.day)+"%",top:y(p.value)+"%"}}/>)}
    </div>
    <div className="fc-axis"><span>{last.day === points[0].day ? "Latest sample" : `${last.day-points[0].day} days before latest`}</span>
      <span>{ahead ? `+${ahead} days` : points.length > 1 ? "Latest sample" : ""}</span></div>
    <details><summary>Daily readings</summary>
      <p>Days are numbered from the start of the {f.days_examined}-day window. Gaps indicate missing days.</p>
      <ul>{points.map(p=><li key={p.day}>Day {p.day+1} · {num(p.value)} {unit}</li>)}</ul>
    </details>
  </figure>;
}

function CrossingEstimate({forecast, checkedAt, demo, limit, unit}: {
  forecast: Forecast; checkedAt?: string; demo: boolean; limit: number; unit: string;
}) {
  const eta = forecast.eta_days;
  const latest = forecast.daily?.at(-1);
  const now = Date.now();
  const checked = demo ? now : Date.parse(checkedAt ?? "");
  if (eta == null || !latest || !Number.isFinite(checked)) return <p>Run a fresh check to estimate the crossing date.</p>;
  // Forecast days are rolling 24-hour buckets. Anchor the estimate to the end
  // of the last sampled bucket, which may precede the assessment by several days.
  const dayMs = 86_400_000;
  const missingDays = forecast.days_examined - 1 - latest.day;
  const crossing = checked + (eta - missingDays) * dayMs;
  const date = new Date(crossing).toLocaleDateString("en-GB", {day:"numeric", month:"long", year:"numeric"});
  const days = Math.round((crossing - now) / dayMs * 10) / 10;
  const remaining = days < 1 ? "less than a day away" : `about ${days} ${days === 1 ? "day" : "days"} away`;
  return <div className="fc-warning">
    <strong>{demo ? "Simulated early warning" : "Early warning"} · Limit of {num(limit)} {unit}</strong>
    {eta === 0 ? <h3>The trend reached the limit by {date}</h3> :
      crossing <= now ? <h3>The estimated crossing date has passed · {date}</h3> :
      <h3>Estimated limit date · {date} ({remaining})</h3>}
    <p>{crossing <= now ? "Check the latest measurements before acting." : "Review the design and available capacity before this date."} A sustained violation still requires measured evidence.</p>
  </div>;
}

export function ForecastPanel({approved, verdict}: {approved?: Spec; verdict: Verdict | null}) {
  const [demo, setDemo] = useState(false);
  const [rate, setRate] = useState(5);
  const v = approved && verdict?.spec_id === approved.id ? verdict : null;
  const rule = approved?.spec;
  const f = demo ? example(rate) : v?.status === "SUPPORTED" ? v.detail?.forecast : undefined;
  const unit = demo ? "requests/s" : String(rule?.unit ?? "");
  const limit = demo ? 100 : Number(rule?.threshold);
  const lower = !demo && String(rule?.comparator).startsWith(">");
  const message = demo ? null : !rule ? "Approve a check to forecast its limit. You can explore the traffic simulation now." : unavailable(v, f);
  const warning = f?.status === "TRENDING_TO_BREACH";
  const slope = f?.slope_per_day;
  const eta = f?.eta_days;
  return <Card title="Early Warning & Forecast" className="fc-panel" actions={
    <button className="secondary small" onClick={()=>setDemo(!demo)}>{demo ? "Exit simulation" : "Try simulation"}</button>}>
    <p>DriftWatch uses linear regression to fit a trend line to past runtime measurements and estimate when this assumption may stop holding. Use the estimate to review your architecture and plan capacity before a sustained violation occurs.</p>
    {demo ? <div className="fc-demo">
      <strong>Simulation · Sample traffic only</strong>
      <p>Latest peak 85 requests/s · Limit 100 requests/s. This example never changes your history, alerts or check.</p>
      <label>Daily increase · {rate} requests/s per day
        <input type="range" min="0" max="10" step="1" value={rate} onChange={e=>setRate(Number(e.target.value))}/>
      </label>
    </div> : v && <p className="muted">Latest check · {when(v.evaluated_at)}</p>}
    <div aria-live="polite">
      {message ? <><h3>Estimated date unavailable</h3><p>{message}</p></> : f && slope != null && <>
        {warning && eta != null
          ? <CrossingEstimate forecast={f} checkedAt={v?.evaluated_at} demo={demo} limit={limit} unit={unit}/>
          : <h3>No early warning</h3>}
        <p>{lower ? "Daily lows" : "Daily peaks"} {slope === 0 ? "are flat" :
          `are ${slope > 0 ? "rising" : "falling"} by ${num(Math.abs(slope))} ${unit} per day`}.
          {" "}{warning ? "The estimated date can change as the trend changes." : slope !== 0 && (f.r2 ?? 0) < 0.5 ?
            "The readings vary too much for a reliable projection." : `No crossing is projected within ${f.horizon_days} days.`}</p>
      </>}
    </div>
    {f && Number.isFinite(limit) && <TrendChart f={f} limit={limit} unit={unit} lower={lower}/>}
    <details><summary>How forecasting works</summary>
      <p>While a check is supported, DriftWatch samples its metric hourly over 14 days. It fits a line to daily peaks for upper limits or daily lows for lower limits. It needs at least 5 days of readings.</p>
      <p>A warning requires a trend toward the limit, a fit score (R²) of at least 0.5 and a projected crossing within 30 days of the latest sampled day. A projection alone never changes the verdict.</p>
    </details>
  </Card>;
}
