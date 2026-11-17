"""Deterministic, injection-safe PromQL construction from a validated ACS.

The query text is derived only from validated fields; label values are escaped.
A model therefore never writes raw PromQL in the DriftWatch method itself.
"""

from __future__ import annotations

from .acs import Aggregation, AssumptionCheckSpec


def _escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')


def selector(metric: str, scope: dict[str, str], extra: str = "") -> str:
    matchers = [f'{key}="{_escape(scope[key])}"' for key in sorted(scope)]
    if extra:
        matchers.append(extra)
    return f"{metric}{{{','.join(matchers)}}}" if matchers else metric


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
    if spec.aggregation is Aggregation.ERROR_RATIO:
        errors = selector(spec.metric, scope, f'{spec.error_label}=~"{_escape(spec.error_regex or "")}"')
        total = selector(spec.metric, scope)
        # "or" keeps the ratio at 0 when requests exist but no error series does.
        return (
            f"(sum(rate({errors}[{window}])) or (sum(rate({total}[{window}])) * 0))"
            f" / sum(rate({total}[{window}]))"
        )
    raise AssertionError(f"unhandled aggregation {spec.aggregation}")


def scope_match(spec: AssumptionCheckSpec) -> str:
    """Series selector used to check that the declared scope exists at all."""

    metric = spec.metric + ("_bucket" if spec.aggregation is Aggregation.HISTOGRAM_QUANTILE else "")
    return selector(metric, dict(spec.scope))


def freshness_query(spec: AssumptionCheckSpec) -> str:
    """Timestamp of the newest raw sample in scope, per evaluation step."""

    return f"max(timestamp({scope_match(spec)}))"
