"""Minimal read-only Prometheus HTTP API client (standard library only)."""

from __future__ import annotations

import http.client
import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Sequence

from .evaluator import QueryError

MAX_RESPONSE_BYTES = 32 * 1024 * 1024


class PrometheusSource:
    """Implements :class:`MetricsSource` against ``/api/v1``."""

    def __init__(self, base_url: str, *, timeout: float = 10.0) -> None:
        parsed = urllib.parse.urlparse(base_url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("base_url must be an http(s) URL")
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def describe(self) -> str:
        return f"prometheus:{self.base_url}"

    def _get(self, path: str, params: list[tuple[str, str]]) -> Any:
        url = f"{self.base_url}{path}?{urllib.parse.urlencode(params)}"
        try:
            with urllib.request.urlopen(url, timeout=self.timeout) as response:  # noqa: S310
                payload = json.loads(response.read(MAX_RESPONSE_BYTES + 1)[:MAX_RESPONSE_BYTES].decode("utf-8"))
        except (OSError, ValueError, http.client.HTTPException) as exc:  # URLError is an OSError
            raise QueryError(f"{path}: {exc}") from exc
        if not isinstance(payload, dict):
            raise QueryError(f"{path}: unexpected response")
        if payload.get("status") != "success":
            raise QueryError(f"{path}: {payload.get('errorType')}: {payload.get('error')}")
        return payload.get("data")

    def series_exists(self, match: str, start: float, end: float) -> bool:
        data = self._get(
            "/api/v1/series",
            [("match[]", match), ("start", _ts(start)), ("end", _ts(end))],
        )
        return bool(data)

    def query_range(
        self, query: str, start: float, end: float, step: int
    ) -> Sequence[tuple[float, float]]:
        data = self._get(
            "/api/v1/query_range",
            [("query", query), ("start", _ts(start)), ("end", _ts(end)), ("step", str(step))],
        )
        if not isinstance(data, dict) or data.get("resultType") != "matrix":
            raise QueryError("query_range: expected a matrix result")
        result = data.get("result") or []
        if len(result) > 1:
            raise QueryError(f"query_range: expected one aggregated series, got {len(result)}")
        if not result:
            return []
        return [(float(ts), float(value)) for ts, value in result[0].get("values", [])]

    def query_range_by_series(
        self, query: str, start: float, end: float, step: int
    ) -> list[tuple[dict[str, str], list[tuple[float, float]]]]:
        """All result series with their labels (for evidence tables)."""

        data = self._get(
            "/api/v1/query_range",
            [("query", query), ("start", _ts(start)), ("end", _ts(end)), ("step", str(step))],
        )
        if not isinstance(data, dict) or data.get("resultType") != "matrix":
            raise QueryError("query_range: expected a matrix result")
        return [
            (dict(item.get("metric", {})), [(float(t), float(v)) for t, v in item.get("values", [])])
            for item in data.get("result") or []
        ]

    def metric_catalog(self, *, exclude_prefixes: tuple[str, ...] = ()) -> list[dict[str, Any]]:
        """Metric names with type/help and observed label names, for translation prompts.

        Histograms are listed with their queryable sub-series: ``<name>`` (histogram,
        for quantiles), ``<name>_count`` (counter of observations, e.g. requests) and
        ``<name>_sum`` (counter of summed observed values). Label names exclude
        ``le``, ``instance`` and ``job``, which do not describe the measured population.
        """

        metadata = self._get("/api/v1/metadata", []) or {}
        catalog = []
        for name in sorted(metadata):
            if name.startswith(exclude_prefixes):
                continue
            entry = metadata[name][0] if metadata[name] else {}
            metric_type = entry.get("type", "unknown")
            help_text = entry.get("help", "")
            if metric_type == "histogram":
                labels = self._labels(f'{{__name__=~"{name}_(bucket|count|sum)"}}')
                catalog.append(_entry(name, "histogram", help_text, labels))
                catalog.append(
                    _entry(f"{name}_count", "counter", f"number of observations of: {help_text}", labels)
                )
                catalog.append(
                    _entry(f"{name}_sum", "counter", f"sum of observed values of: {help_text}", labels)
                )
            else:
                catalog.append(_entry(name, metric_type, help_text, self._labels(name)))
        return catalog

    def _labels(self, match: str) -> list[str]:
        labels = self._get("/api/v1/labels", [("match[]", match)]) or []
        return sorted(label for label in labels if label not in _NON_POPULATION_LABELS)


_NON_POPULATION_LABELS = {"__name__", "le", "instance", "job"}


def _entry(name: str, metric_type: str, help_text: str, labels: list[str]) -> dict[str, Any]:
    return {"name": name, "type": metric_type, "help": help_text, "labels": labels}


def _ts(value: float) -> str:
    return f"{value:.3f}"
