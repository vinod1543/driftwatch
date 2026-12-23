"""Grounded recommendations from a verdict (``recommend-v1``).

Every recommendation is derived by fixed rules from the verdict's reason code and
its recorded evidence (values, times, query, scope). Nothing is inferred beyond that
evidence: a contradicted assumption is a prompt to REVIEW the decision, never a
claim that the decision is wrong or a diagnosis of the cause.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Mapping

from .gap_analysis import explain

RECOMMEND_VERSION = "recommend-v1"


def _clock(ts: float | None) -> str:
    if ts is None:
        return "unknown time"
    return datetime.fromtimestamp(float(ts), UTC).strftime("%Y-%m-%d %H:%M UTC")


def _num(value: Any) -> str:
    if value is None:
        return "n/a"
    value = float(value)
    return f"{value:.3g}" if abs(value) < 1000 else f"{value:,.0f}"


def recommend(verdict: Mapping[str, Any], spec: Mapping[str, Any], *, adr_title: str = "") -> list[dict]:
    """Return recommendations, most important first. ``verdict`` is a Verdict.to_dict()."""

    reason = verdict.get("reason")
    unit = spec.get("unit", "")
    bound = f"{spec.get('comparator', '')} {_num(spec.get('threshold'))} {unit}".strip()
    scope = ", ".join(f"{k}={v}" for k, v in sorted((spec.get("scope") or {}).items())) or "system-wide"
    adr = f"'{adr_title}'" if adr_title else "the source ADR"
    evidence = {
        "query": verdict.get("query"),
        "window_start": _clock(verdict.get("window_start")),
        "evaluated_at": _clock(verdict.get("evaluated_at")),
        "observed_min": verdict.get("observed_min"),
        "observed_max": verdict.get("observed_max"),
        "coverage": verdict.get("coverage"),
        "newest_sample_age_seconds": verdict.get("newest_sample_age_seconds"),
    }
    recs: list[dict] = []

    def add(priority: str, kind: str, title: str, action: str, **extra: Any) -> None:
        recs.append({"priority": priority, "kind": kind, "title": title, "action": action,
                     "evidence": {**evidence, **extra}, "version": RECOMMEND_VERSION})

    if reason == "VIOLATION_PERSISTED":
        runs = verdict.get("violation_runs") or []
        start = max(runs, key=lambda pair: pair[1] - pair[0])[0] if runs else None
        lower = spec.get("comparator") in (">", ">=")
        extreme = verdict.get("observed_min" if lower else "observed_max")
        add("high", "REVIEW_DECISION",
            f"Limit crossed for {_num(verdict.get('longest_violation_seconds'))} s "
            f"({'minimum' if lower else 'maximum'} {_num(extreme)} {unit}, bound {bound})",
            f"Review the decision in {adr}: its assumption did not hold for {scope} from {_clock(start)}. "
            "Decide whether to revisit the decision or record an ADR amendment with this evidence.",
            longest_violation_seconds=verdict.get("longest_violation_seconds"), violation_runs=runs)
        if verdict.get("stale") or verdict.get("under_covered"):
            add("medium", "FIX_TELEMETRY", "Telemetry was also incomplete in this window",
                "The violation is real, but later evidence is stale or sparse; restore monitoring to see "
                "whether it is still ongoing.")
    elif reason == "TRANSIENT_EXCURSIONS_ONLY":
        add("low", "WATCH", f"Holding, but brief excursions beyond {bound} occurred",
            f"No excursion lasted {spec.get('persistence_seconds')} s, so the assumption holds under the "
            f"policy. Peak observed: {_num(verdict.get('observed_max'))} {unit}. Watch the trend; "
            "repeated excursions may precede a sustained violation.",
            longest_violation_seconds=verdict.get("longest_violation_seconds"))
    if reason in ("WITHIN_BOUND", "TRANSIENT_EXCURSIONS_ONLY"):
        trend = verdict.get("forecast") or {}
        if trend.get("status") == "TRENDING_TO_BREACH":
            recs.insert(0, {"priority": "medium", "kind": "EARLY_WARNING",
                            "title": f"Early warning: at the current trend, the bound {bound} is reached in "
                                     f"about {_num(trend.get('eta_days'))} days",
                            "action": f"Daily peaks are rising by about {_num(trend.get('slope_per_day'))} {unit} "
                                      f"per day (fit R2 {trend.get('r2')}). Review {adr} before the assumption "
                                      "breaks; this is a projection, not an observed violation.",
                            "evidence": {**evidence, "forecast": trend}, "version": RECOMMEND_VERSION})
    if reason == "WITHIN_BOUND":
        add("info", "NONE", "Assumption holding",
            f"Observed {_num(verdict.get('observed_min'))}–{_num(verdict.get('observed_max'))} {unit}, "
            f"within {bound}. No action needed.")
    elif reason == "STALE":
        add("medium", "FIX_TELEMETRY", "Evidence is stale: cannot tell whether the assumption holds",
            f"The newest measurement for {scope} is {_num(verdict.get('newest_sample_age_seconds'))} s old "
            f"(limit {spec.get('max_staleness_seconds')} s). Check the exporter and the Prometheus scrape "
            "target for this service.")
    elif reason == "NO_DATA":
        add("medium", "FIX_TELEMETRY", "No measurements in the assessment window",
            f"Series for {scope} existed before but none arrived in this window. Check whether the service "
            "or its metrics endpoint is down, or whether scraping stopped.")
    elif reason == "INSUFFICIENT_COVERAGE":
        add("medium", "FIX_TELEMETRY", "Too few measurements to conclude",
            f"Only {_num((verdict.get('coverage') or 0) * 100)}% of the window has measurements "
            f"(needs {_num(float(spec.get('min_coverage', 0)) * 100)}%). Check scrape reliability.")
    elif reason == "POSSIBLE_HIDDEN_BREACH":
        plan = verdict.get("grid")
        guidance = " ".join(explain(plan)[2:]) if plan else ""
        add("medium", "FIX_TELEMETRY", "Missing samples could hide a sustained breach",
            "Check the archived measurements for this window. Offsets start at the beginning "
            "of the window. " + guidance + " Verify raw scrape timing before reassessing.")
    elif reason == "GAP_DURING_BREACH":
        add("medium", "FIX_TELEMETRY", "The breach duration is uncertain",
            "Measurements crossed the limit but raw scrapes did not establish continuous "
            "coverage for the required duration. Check scrape gaps and the evaluation interval.")
    elif reason == "SCOPE_NOT_OBSERVED":
        add("high", "FIX_CHECK", "The monitored service/environment has never been observed",
            f"No series matches {scope}. Either the labels in the check are wrong or the service is not "
            "instrumented. Edit the check's scope (a new version needs approval) or add instrumentation.")
    elif reason == "QUERY_FAILED":
        add("medium", "FIX_MONITORING", "The metrics backend did not answer",
            "Check that Prometheus is reachable and the query is valid; the check will retry on the next cycle.",
            error=verdict.get("detail"))
    return recs
