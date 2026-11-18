"""Prompt-content privacy audit (protocol-v13, claim C).

Counts, per method, how many runtime metric values were sent to an LLM. Uses the
recorded exchanges (<out>/llm-recordings.jsonl) and links each request hash to its
method through interpretations.jsonl and results.jsonl.

A runtime value is a time-stamped measurement in a prompt, e.g. ``120s=53.2`` in
llm-direct's evidence table. Operator bounds and policy tolerances are configuration,
not telemetry, and are not counted. Raw prompts are inspected locally only.

Usage: python scripts/research/privacy_audit.py <results-dir>
"""

from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

SAMPLE = re.compile(r"\b\d+s=-?\d+(?:\.\d+)?\b")  # "<seconds from window start>s=<value>"


def main() -> int:
    out = Path(sys.argv[1])
    owner: dict[str, str] = {}
    for line in (out / "interpretations.jsonl").open(encoding="utf-8"):
        record = json.loads(line)
        state = record["state"]
        for completion in state.get("completions", []) or []:
            owner[completion["request_hash"]] = record["method"]
        if state.get("request_hash"):
            owner[state["request_hash"]] = record["method"]
    for line in (out / "results.jsonl").open(encoding="utf-8"):
        row = json.loads(line)
        digest = (row.get("detail") or {}).get("request_hash")
        if digest:
            owner[digest] = row["method"]

    calls, values, prompts_with_values = defaultdict(int), defaultdict(int), defaultdict(int)
    recordings = out / "llm-recordings.jsonl"
    for line in recordings.open(encoding="utf-8") if recordings.exists() else []:
        record = json.loads(line)
        method = owner.get(record["request_hash"], "unattributed")
        text = "\n".join(m["content"] for m in record["messages"])
        found = len(SAMPLE.findall(text))
        calls[method] += 1
        values[method] += found
        prompts_with_values[method] += bool(found)

    print(f"{'method':24s} {'LLM calls':>9s} {'prompts w/ telemetry':>21s} {'runtime values sent':>20s}")
    summary = {}
    for method in sorted(calls):
        summary[method] = {"calls": calls[method], "prompts_with_runtime_values": prompts_with_values[method],
                           "runtime_values_sent": values[method]}
        print(f"{method:24s} {calls[method]:9d} {prompts_with_values[method]:21d} {values[method]:20d}")
    (out / "privacy_audit.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
