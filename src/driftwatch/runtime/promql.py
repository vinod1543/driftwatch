"""Deterministic, injection-safe PromQL construction from a validated ACS.

The query text is derived only from validated fields; label values are escaped.
A model therefore never writes raw PromQL in the DriftWatch method itself.
"""

from __future__ import annotations

from .acs import Aggregation, AssumptionCheckSpec


def _escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')


def selector(metric: str, scope: dict[str, str]) -> str:
    if not scope:
        return metric
    matchers = ",".join(f'{key}="{_escape(scope[key])}"' for key in sorted(scope))
    return f"{metric}{{{matchers}}}"


def build_query(spec: AssumptionCheckSpec) -> str:
    """Return the PromQL expression producing one value per evaluation step."""

    window = f"{spec.rate_window_seconds}s"
    scope = dict(spec.scope)
    if spec.aggregation is Aggregation.RATE_SUM:
        return f"sum(rate({selector(spec.metric, scope)}[{window}]))"
    if spec.aggregation is Aggregation.GAUGE_SUM:
        return f"sum({selector(spec.metric, scope)})"
    if spec.aggregation is Aggregation.GAUGE_MAX:
        return f"max({selector(spec.metric, scope)})"
    if spec.aggregation is Aggregation.HISTOGRAM_QUANTILE:
        inner = f"sum by (le) (rate({selector(spec.metric + '_bucket', scope)}[{window}]))"
        return f"histogram_quantile({spec.quantile!r}, {inner})"
    raise AssertionError(f"unhandled aggregation {spec.aggregation}")


def scope_match(spec: AssumptionCheckSpec) -> str:
    """Series selector used to check that the declared scope exists at all."""

    metric = spec.metric + ("_bucket" if spec.aggregation is Aggregation.HISTOGRAM_QUANTILE else "")
    return selector(metric, dict(spec.scope))


def freshness_query(spec: AssumptionCheckSpec) -> str:
    """Timestamp of the newest raw sample in scope, per evaluation step."""

    return f"max(timestamp({scope_match(spec)}))"
