"""Engineering test: resume after a hard stop that tore the last JSONL line."""

import json
import tempfile
import unittest
from pathlib import Path

from driftwatch.experiment.methods import Template
from driftwatch.jsonl_tail import repair_tail
from test_experiment_runner import CATALOG, RateSource, make_run

from driftwatch.experiment.runner import run_benchmark

ITEM = {"assumption_id": "a1", "text": "We expect fewer than 100 requests per second.",
        "service": "front-end", "env": "prod", "context": "", "testbed_threshold": 100,
        "upper": True, "family": "THROUGHPUT"}


class RepairTailTests(unittest.TestCase):
    def check(self, content: bytes, expected: bytes, verdict: str):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "x.jsonl"
            path.write_bytes(content)
            self.assertEqual(repair_tail(path), verdict)
            self.assertEqual(path.read_bytes(), expected)

    def test_cases(self):
        self.check(b'{"a": 1}\n', b'{"a": 1}\n', "ok")
        self.check(b"", b"", "ok")
        self.check(b'{"a": 1}\n{"b": 2}', b'{"a": 1}\n{"b": 2}\n', "newline-added")
        self.check(b'{"a": 1}\n{"b": ', b'{"a": 1}\n', "torn-dropped")
        self.check(b'{"a": 1}\n{"b": "\xc3', b'{"a": 1}\n', "torn-dropped")  # cut inside "é"
        self.check(b'{"b": ', b"", "torn-dropped")

    def test_missing_file(self):
        self.assertEqual(repair_tail(Path(tempfile.gettempdir()) / "does-not-exist-dw.jsonl"), "ok")


class ResumeTests(unittest.TestCase):
    def resume_after(self, damage):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            runs = [make_run(root, 50), make_run(root, 60)]
            out = root / "out"
            method = lambda: Template(RateSource(50), CATALOG)  # noqa: E731
            run_benchmark(items=[ITEM], runs=runs[:1], methods=[method()], scopes_by_target={},
                          out_dir=out, log=lambda *_: None)
            path = out / "results.jsonl"
            damage(path)
            for _ in range(2):  # two resumes: the second must change nothing
                run_benchmark(items=[ITEM], runs=runs, methods=[method()], scopes_by_target={},
                              out_dir=out, log=lambda *_: None)
            # Split on LF only: splitlines() also accepts a bare CR and would hide a glued record.
            lines = [x for x in path.read_bytes().decode("utf-8").split("\n") if x.strip()]
            keys = [json.loads(line)["run_id"] for line in lines]
            self.assertEqual(sorted(keys), ["run-50", "run-60"])  # every line parses, no duplicates
            for name in ("interpretations.jsonl",):
                for line in (out / name).read_text(encoding="utf-8").splitlines():
                    json.loads(line)

    def test_torn_record(self):
        self.resume_after(lambda p: p.write_bytes(p.read_bytes()[:-40]))

    def test_missing_newline(self):
        self.resume_after(lambda p: p.write_bytes(p.read_bytes().rstrip(b"\r\n")))  # CRLF on Windows

    def test_torn_utf8(self):
        self.resume_after(lambda p: p.write_bytes(p.read_bytes()[:-40] + b'"\xc3'))


if __name__ == "__main__":
    unittest.main()
