"""One read-only Prometheus archive session per recovery, with cumulative limits."""

from __future__ import annotations

import http.client
import json
import math
from urllib.parse import urlencode, urlsplit


class ArchiveStop(Exception):
    """A reason for stopping without using an incomplete response."""


def _endpoint(url: str):
    parsed = urlsplit(url)
    if (parsed.scheme not in {"http", "https"} or not parsed.hostname
            or parsed.username is not None or parsed.query or parsed.fragment
            or parsed.port == 0):
        raise ValueError("Expected an archive HTTP(S) endpoint without credentials or query")
    return parsed


def _identity(url: str):
    parsed = _endpoint(url)
    return (parsed.scheme, parsed.hostname, parsed.port or (443 if parsed.scheme == "https" else 80),
            parsed.path.rstrip("/"))


class Archive:
    """Charge HTTP attempts and body bytes read, excluding headers and transport overhead."""

    def __init__(self, url: str, *, max_calls: int, max_bytes: int, live: str | None = None):
        if (type(max_calls) is not int or not 2 <= max_calls <= 20
                or type(max_bytes) is not int or not 1 <= max_bytes <= 2**20):
            raise ValueError("Expected 2–20 requests and 1–1048576 response bytes")
        self.endpoint = _endpoint(url)
        if live and _identity(live) == _identity(url):
            raise ValueError("Use a separate historical archive")
        self.max_calls, self.max_bytes = max_calls, max_bytes
        self.calls = self.bytes = 0

    def pair(self, queries: tuple[str, str], start: float, end: float, step: int):
        if self.calls + 2 > self.max_calls:
            raise ArchiveStop("CALL_LIMIT")
        return tuple(self._query(query, start, end, step) for query in queries)

    def _query(self, query: str, start: float, end: float, step: int):
        if self.bytes >= self.max_bytes:
            raise ArchiveStop("BYTE_LIMIT")
        params = urlencode(dict(query=query, start=f"{start:.3f}", end=f"{end:.3f}", step=step))
        url = self.endpoint
        path = url.path.rstrip("/") + "/api/v1/query_range?" + params
        connection = http.client.HTTPSConnection if url.scheme == "https" else http.client.HTTPConnection
        conn = connection(url.hostname, url.port, timeout=3)
        body = bytearray()
        self.calls += 1
        try:
            conn.request("GET", path, headers={"Accept-Encoding": "identity"})
            with conn.getresponse() as response:
                if response.status != 200:
                    raise ArchiveStop("HTTP_ERROR")
                while self.bytes < self.max_bytes:
                    chunk = response.read1(min(16384, self.max_bytes - self.bytes))
                    if not chunk:
                        break
                    body.extend(chunk)
                    self.bytes += len(chunk)
                if response.length or not response.isclosed():
                    raise ArchiveStop("BYTE_LIMIT" if self.bytes == self.max_bytes else "INCOMPLETE")
            return _matrix(json.loads(body), start, end, step)
        except (http.client.HTTPException, OSError) as exc:
            raise ArchiveStop("UNAVAILABLE") from exc
        except (ValueError, TypeError, IndexError, AttributeError, KeyError, OverflowError, RecursionError) as exc:
            raise ArchiveStop("INVALID_RESPONSE") from exc
        finally:
            conn.close()


def _matrix(payload: dict, start: float, end: float, step: int) -> dict[float, float]:
    data = payload["data"]
    rows = data["result"]
    if (payload["status"] != "success" or payload.get("warnings")
            or data["resultType"] != "matrix" or not isinstance(rows, list) or len(rows) > 1):
        raise ArchiveStop("INVALID_RESPONSE")
    points = {}
    seen = set()
    if rows:
        values = rows[0]["values"]
        if not isinstance(values, list):
            raise ArchiveStop("INVALID_RESPONSE")
        for pair in values:
            if (not isinstance(pair, list) or len(pair) != 2 or type(pair[0]) not in (int, float)
                    or not isinstance(pair[1], str)):
                raise ArchiveStop("INVALID_RESPONSE")
            ts, value = float(pair[0]), float(pair[1])
            slot = round((ts - start) / step)
            if (not start <= ts <= end or slot in seen or ts != round(start + slot * step, 3)):
                raise ArchiveStop("INVALID_RESPONSE")
            seen.add(slot)
            if math.isfinite(value):
                points[ts] = value
    return points
