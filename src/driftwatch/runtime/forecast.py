"""Early warning: trend of an approved check towards its bound (``forecast-v1``).

Product feature (not a research claim). Deterministic and explainable: the check's own
aggregate is read hourly over the last ``days``; each day contributes its peak (upper
bounds) or trough (lower bounds); an ordinary least-squares line through the daily
values gives a slope per day. A warning is raised only when the trend points towards
the bound, explains the data reasonably (R^2 >= min_r2), and the fitted line crosses the
bound within ``horizon_days``. No language model is involved.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from .acs import AssumptionCheckSpec, Comparator
from .evaluator import MetricsSource, QueryError
from .promql import build_query

FORECAST_VERSION = "forecast-v1"


def _fit(xs: list[float], ys: list[float]) -> tuple[float, float, float]:
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx == 0:
        return 0.0, my, 0.0
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True)) / sxx
    intercept = my - slope * mx
    ss_tot = sum((y - my) ** 2 for y in ys)
    ss_res = sum((y - (intercept + slope * x)) ** 2 for x, y in zip(xs, ys, strict=True))
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0
    return slope, intercept, r2


def forecast(
    spec: AssumptionCheckSpec,
    source: MetricsSource,
    at: float,
    *,
    days: int = 14,
    horizon_days: float = 30.0,
    min_days: int = 5,
    min_r2: float = 0.5,
) -> dict[str, Any]:
    base = {"version": FORECAST_VERSION, "days_examined": days, "horizon_days": horizon_days}
    try:
        samples = source.query_range(build_query(spec), at - days * 86400, at, 3600)
    except QueryError as exc:
        return {**base, "status": "NO_TREND_DATA", "detail": str(exc)[:200]}
    upper = spec.comparator in (Comparator.LE, Comparator.LT)
    per_day: dict[int, list[float]] = defaultdict(list)
    for ts, value in samples:
        day = int((float(ts) - (at - days * 86400)) // 86400)
        if value == value and day < days:  # not NaN; complete days only (a partial day understates its peak)
            per_day[day].append(float(value))
    if len(per_day) < min_days:
        return {**base, "status": "INSUFFICIENT_HISTORY", "days_with_data": len(per_day)}
    xs = sorted(per_day)
    ys = [max(per_day[d]) if upper else min(per_day[d]) for d in xs]
    slope, intercept, r2 = _fit([float(x) for x in xs], ys)
    latest_fit = intercept + slope * xs[-1]
    threshold = float(spec.threshold)
    towards = slope > 0 if upper else slope < 0
    eta = None
    if towards and slope != 0:
        eta = max(0.0, (threshold - latest_fit) / slope)
    trending = towards and eta is not None and eta <= horizon_days and r2 >= min_r2
    return {
        **base,
        "status": "TRENDING_TO_BREACH" if trending else "STABLE",
        "slope_per_day": slope,
        "r2": round(r2, 3),
        "latest_fitted": latest_fit,
        "threshold": threshold,
        "eta_days": round(eta, 1) if eta is not None else None,
        "daily": [{"day": d, "value": v} for d, v in zip(xs, ys, strict=True)],
    }
