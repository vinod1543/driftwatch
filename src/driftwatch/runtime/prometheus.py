"""Minimal read-only Prometheus HTTP API client (standard library only)."""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Sequence

from .evaluator import QueryError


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
                payload = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            raise QueryError(f"{path}: {exc}") from exc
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

    def metric_catalog(self) -> list[dict[str, Any]]:
        """Metric names with type/help and observed label names, for translation prompts."""

        metadata = self._get("/api/v1/metadata", []) or {}
        catalog = []
        for name in sorted(metadata):
            entry = metadata[name][0] if metadata[name] else {}
            labels = self._get("/api/v1/labels", [("match[]", name)]) or []
            catalog.append(
                {
                    "name": name,
                    "type": entry.get("type", "unknown"),
                    "help": entry.get("help", ""),
                    "labels": [label for label in labels if label != "__name__"],
                }
            )
        return catalog


def _ts(value: float) -> str:
    return f"{value:.3f}"
