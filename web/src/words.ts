// Turns DriftWatch's technical values into plain English.
// Keep every user-facing explanation here so the wording stays consistent.

export type Forecast = {
  status: "NO_TREND_DATA" | "INSUFFICIENT_HISTORY" | "STABLE" | "TRENDING_TO_BREACH";
  days_examined: number; days_with_data?: number; horizon_days: number;
  slope_per_day?: number; latest_fitted?: number; r2?: number; eta_days?: number | null;
  daily?: {day: number; value: number}[];
};
export type Verdict = {
  id: string; spec_id: string; assumption_id: string; evaluated_at: string; status: string; reason: string;
  previous_status: string | null; changed: boolean; acknowledged: boolean; recoverable?: boolean;
  detail: { forecast?: Forecast; observed_max?: number | null; observed_min?: number | null; coverage?: number; sample_count?: number; expected_samples?: number; newest_sample_age_seconds?: number; detail?: string; query?: string; discarded_points?: number; longest_violation_seconds?: number; stale?: boolean; under_covered?: boolean; evaluator_version?: string } | null;
};
export type Spec = {
  id: string; assumption_id: string; version: number; status: string; origin: string; spec: Record<string, unknown> | null;
  note: string | null; created_at: string; approved_at: string | null; approved_by: string | null; interval_seconds?: number; schedule?: string;
};
export type Recommendation = { priority: "high" | "medium" | "low" | "info"; kind: string; title: string; action: string; evidence: Record<string, unknown>; version?: string };
export type Assumption = {
  recommendations?: Recommendation[]; id: string; text: string; source_title: string; source_url: string | null; service: string;
  environment: string; context: string; created_at: string; spec_count: number; approved_spec_id: string | null; monitoring: boolean; latest_verdict: Verdict | null;
};
export type DecisionReview = { id: string; outcome: string; reviewed_by: string; rationale: string; created_at: string; spec_id: string; verdict_id: string; evaluated_at: string; status: string; reason: string };
type Recovery = {
  strategy: string; ranges: [number, number][]; max_bytes: number;
  id: string; verdict_id: string; spec_id: string; requested_by: string; created_at: string; evaluated_at: string;
  status: string; reason: string; stop: string; calls: number; body_bytes: number; recovered_count: number;
  offsets: number[]; accepted_offsets: number[];
};
export type AssumptionDetail = Assumption & {
  specs: Spec[]; reviews: DecisionReview[]; archive_enabled: boolean; recoveries: Recovery[];
};

// ---------- The three answers ----------
export type StatusKey = "holding" | "broken" | "unsure" | "waiting" | "setup";
export const STATUS: Record<StatusKey, { label: string; icon: string; tech: string; meaning: string }> = {
  holding: { label: "Still true", icon: "✓", tech: "SUPPORTED", meaning: "Live measurements show the assumption still holds." },
  broken: { label: "Broken", icon: "✕", tech: "CONTRADICTED", meaning: "Live measurements show the assumption no longer holds. The decision that depends on it should be reviewed." },
  unsure: { label: "Can't tell", icon: "?", tech: "UNCERTAIN", meaning: "The measurements are missing, too old or too few, so DriftWatch refuses to guess." },
  waiting: { label: "Waiting for first check", icon: "…", tech: "PENDING", meaning: "The check is approved; the first result will appear within its schedule." },
  setup: { label: "Needs setup", icon: "○", tech: "NOT MONITORED", meaning: "No approved check yet. Open it and set up how to check it." },
};
export function statusOf(a: { latest_verdict: Verdict | null; monitoring: boolean }): StatusKey {
  const v = a.latest_verdict;
  if (v && a.monitoring) return verdictKey(v.status);
  return a.monitoring ? "waiting" : "setup";
}
export function verdictKey(status: string): StatusKey {
  return status === "SUPPORTED" ? "holding" : status === "CONTRADICTED" ? "broken" : "unsure";
}

export const REASONS: Record<string, string> = {
  WITHIN_BOUND: "The measurements stayed within the limit.",
  TRANSIENT_EXCURSIONS_ONLY: "There were short spikes over the limit, but none lasted long enough to count.",
  VIOLATION_PERSISTED: "The limit was crossed for longer than allowed.",
  STALE: "The newest measurements are too old, so the result can't be trusted.",
  NO_DATA: "No measurements were found for this service.",
  INSUFFICIENT_COVERAGE: "Too few measurements to be sure. This is normal for the first minutes after monitoring starts.",
  SCOPE_NOT_OBSERVED: "This service or environment never appeared in the measurements. Check the names.",
  QUERY_FAILED: "DriftWatch couldn't reach the metrics system (Prometheus).",
  GAP_DURING_BREACH: "The limit was crossed, but gaps in the measurements leave the duration uncertain.",
  POSSIBLE_HIDDEN_BREACH: "Missing readings could hide a breach long enough to count.",
};
export const reasonText = (r: string) => REASONS[r] || r;

// ---------- Times ----------
export function duration(seconds: unknown): string {
  const s = Number(seconds);
  if (!Number.isFinite(s)) return "-";
  if (s < 60) return `${s} second${s === 1 ? "" : "s"}`;
  if (s < 3600) { const m = Math.round(s / 60); return `${m} minute${m === 1 ? "" : "s"}`; }
  if (s < 86400) { const h = Math.round(s / 360) / 10; return `${h} hour${h === 1 ? "" : "s"}`; }
  const d = Math.round(s / 8640) / 10; return `${d} day${d === 1 ? "" : "s"}`;
}
export function ago(t: string | null | undefined): string {
  if (!t) return "never";
  const diff = (Date.now() - new Date(t).getTime()) / 1000;
  if (diff < 45) return "just now";
  if (diff < 3600) return `${Math.round(diff / 60)} min ago`;
  if (diff < 86400) return `${Math.round(diff / 3600)} h ago`;
  return new Date(t).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
}
export const when = (t: string | null | undefined) => (t ? new Date(t).toLocaleString() : "never");

export const SCHEDULES: [string, string][] = [["minute", "Every minute"], ["hourly", "Every hour"], ["daily", "Every day"], ["weekly", "Every week"]];
export const scheduleText = (v?: string) => SCHEDULES.find(x => x[0] === v)?.[1] || "Every minute";

// ---------- What a check measures ----------
export function num(v: unknown, digits = 4): string {
  const n = Number(v);
  return Number.isFinite(n) ? String(Number(n.toPrecision(digits))) : "-";
}
export function measureName(s: Record<string, unknown>): string {
  const metric = String(s.metric || "a metric");
  const unit = String(s.unit || "");
  switch (s.aggregation) {
    case "RATE_SUM": return /request/i.test(unit) || /request/i.test(metric) ? "number of requests per second" : `rate of “${metric}” per second`;
    case "ERROR_RATIO": return "share of requests that fail (error rate)";
    case "HISTOGRAM_QUANTILE": return `${Math.round(Number(s.quantile) * 100)}th-percentile response time (${Math.round(Number(s.quantile) * 100)}% of requests are faster than this)`;
    case "GAUGE_SUM": return `total “${metric}”`;
    case "GAUGE_MAX": return `highest “${metric}” on any instance`;
    default: return `“${metric}”`;
  }
}
const COMPARE: Record<string, string> = { "<=": "stay at or below", "<": "stay below", ">=": "stay at or above", ">": "stay above" };
export function limitText(s: Record<string, unknown>): string {
  return `${COMPARE[String(s.comparator)] || String(s.comparator)} ${num(s.threshold)} ${String(s.unit || "")}`.trim();
}
export function scopeText(s: Record<string, unknown>): string {
  const scope = (s.scope && typeof s.scope === "object" ? s.scope : {}) as Record<string, string>;
  if (s.global_scope) return "the whole system";
  const svc = scope.service ? `the “${scope.service}” service` : "all services";
  const env = scope.env || scope.environment;
  return env ? `${svc} in “${env}”` : svc;
}
/** One sentence a non-engineer can read aloud. */
export function checkSentence(s: Record<string, unknown>): string {
  return `The ${measureName(s)} of ${scopeText(s)} must ${limitText(s)}.`;
}
export function ruleSentence(s: Record<string, unknown>): string {
  return `It only counts as broken if the limit is crossed for ${duration(s.persistence_seconds)} in a row. Each check looks at the last ${duration(s.lookback_seconds)} of measurements.`;
}
/** Every technical field, with a plain explanation, for the "Show details" panel. */
export function technicalRows(s: Record<string, unknown>): [string, string, string][] {
  const v = (k: string) => (s[k] === undefined || s[k] === null || s[k] === "" ? "-" : String(s[k]));
  const scope = s.scope && typeof s.scope === "object" ? Object.entries(s.scope as Record<string, string>).map(([k, x]) => `${k}="${x}"`).join(", ") : "";
  return [
    ["Metric", v("metric"), "The name of the measurement in Prometheus."],
    ["Aggregation", v("aggregation") + (s.quantile != null ? ` (quantile ${s.quantile})` : ""), "How many raw measurements are combined into one number."],
    ["Rule", `value ${v("comparator")} ${v("threshold")} ${v("unit")}`, "The limit the assumption promises."],
    ["Scope (labels)", scope || (s.global_scope ? "global" : "-"), "Which service and environment are measured."],
    ["Must last for", `${v("persistence_seconds")} s`, "How long the limit must be crossed before it counts. Short spikes are ignored."],
    ["Look-back window", `${v("lookback_seconds")} s`, "How much recent history each check reads."],
    ["Step", `${v("step_seconds")} s`, "How often a measurement point is taken inside the window."],
    ["Rate window", `${v("rate_window_seconds")} s`, "The averaging window used to turn counters into per-second rates."],
    ["Staleness limit", `${v("max_staleness_seconds")} s`, "Maximum age of the newest measurement for a positive result."],
    ["Minimum coverage", s.min_coverage != null ? `${Math.round(Number(s.min_coverage) * 100)}%` : "-", "Minimum share of usable points needed to support the assumption."],
    ["Notes", v("interpretation_notes"), "How the AI or the author interpreted the assumption."],
    ["Origin", v("origin"), "HUMAN = written by a person; LLM = drafted by AI."],
  ];
}

export function originText(origin: string): string {
  if (origin.startsWith("LLM")) return `Suggested by AI (${origin.replace(/^LLM:?/, "") || "model"})`;
  if (origin === "HUMAN") return "Written by a person";
  return origin;
}
export const SPEC_STATUS: Record<string, string> = {
  NEEDS_INPUT: "The check needs clarification",
  RETIRED: "Replaced by a newer version",
  DRAFT: "Draft: waiting for approval",
  APPROVED: "Approved: being monitored",
  SUPERSEDED: "Replaced by a newer version",
  NOT_CHECKABLE: "AI says this can't be checked with live data",
  INVALID: "AI's suggestion was not usable",
};

export const FAMILY: Record<string, string> = {
  THROUGHPUT: "Traffic volume", LATENCY: "Speed / response time", CONCURRENCY: "Simultaneous users or connections",
  DATA_VOLUME: "Amount of data", PAYLOAD_SIZE: "Message size", AVAILABILITY_ERRORS: "Errors / uptime",
  RESOURCE_USAGE: "CPU, memory or cost", OTHER_RUNTIME: "Other live behaviour",
};
export const SOURCE: Record<string, string> = {
  RUNTIME: "Can be checked with live measurements", CODE: "Would need the source code to check", CONFIG_DEPLOYMENT: "Would need deployment settings to check",
  ORGANISATIONAL: "About people or the organisation", EXTERNAL: "About the outside world (market, vendors, cost)",
};
