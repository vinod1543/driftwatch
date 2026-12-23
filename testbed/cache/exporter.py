"""Read the small isolated pilot's access log. Never use the client timings as telemetry."""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

LOG = Path("/observations/access.jsonl")


class Exporter(BaseHTTPRequestHandler):
    def do_GET(self):
        raw = LOG.read_bytes() if LOG.exists() else b""
        raw = raw[:raw.rfind(b"\n") + 1]
        if self.path == "/metrics":
            lines = ["# TYPE edge_origin_requests_total counter"]
            rows = [json.loads(line) for line in raw.splitlines()]
            for arm in ("bypass", "cached"):
                count = sum(r["upstream"].isdigit() and r["arm"] == arm for r in rows)
                lines.append(f'edge_origin_requests_total{{arm="{arm}"}} {count}')
            data = ("\n".join(lines) + "\n").encode()
        elif self.path == "/audit":
            data = raw
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; version=0.0.4")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 8081), Exporter).serve_forever()
