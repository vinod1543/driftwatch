"""One-command driver for the confirmatory experiment (protocol v10-v13).

Stages (run in this order; each is resumable, so quota limits only pause it):
  main      spec methods + Su et al. baseline, canonical condition, all repetitions
  direct    llm-direct, canonical condition, first repetition only (budget rule)
  varied    spec methods, varied-phrasing condition
  nobound   spec methods, no-bound condition (abstention)
  repeat    repeatability: seeded 10-item subset, k=3 fresh runs (driftwatch, llm-direct)
  llama     open-weights sensitivity: driftwatch (+ablations) with local llama3.1:8b
  analyze   scores, paper tables, privacy audit, detection latency

Usage: python scripts/research/run_experiment.py STAGE [STAGE ...] [--items data/benchmark/items-test.jsonl]
       python scripts/research/run_experiment.py plan     # show stages and estimated model calls
Primary model comes from .env (DRIFTWATCH_LLM_*); never the Groq selection models.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PY = str(ROOT / ".venv/Scripts/python.exe") if (ROOT / ".venv").exists() else sys.executable
RES = ROOT / "results"
SPEC_METHODS = "driftwatch,driftwatch-no-fresh,driftwatch-no-scope,driftwatch-no-persist,template,llm-promql"
SELECTION_MODELS = {"openai/gpt-oss-120b", "qwen/qwen3.8-27b"}


def run(args: list[str], env: dict | None = None) -> None:
    print("$", " ".join(args), flush=True)
    subprocess.run([PY, *args], check=True, cwd=ROOT, env={**os.environ, "PYTHONPATH": str(ROOT / "src"), **(env or {})})


def bench(items: Path, out: str, methods: str, *extra: str, env: dict | None = None) -> None:
    run(["scripts/research/run_benchmark.py", "--items", str(items), "--out", str(RES / out),
         "--methods", methods, *extra], env)


def count(items: Path) -> int:
    return sum(1 for line in items.open(encoding="utf-8") if line.strip())


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("stages", nargs="+")
    parser.add_argument("--items", type=Path, default=ROOT / "data/benchmark/items-test.jsonl")
    args = parser.parse_args()
    try:
        from dotenv import load_dotenv

        load_dotenv(ROOT / ".env", override=False)
    except ImportError:
        pass
    if os.environ.get("DRIFTWATCH_LLM_MODEL") in SELECTION_MODELS:
        raise SystemExit("protocol-v10: the selection models must not be the evaluated model")
    n = count(args.items)
    scenarios, reps = 7, 3
    plan = {
        "main": f"~{n * 2 + n} calls (translation+repair, alert rule, Su judge), evaluation is local",
        "direct": f"~{n * scenarios} calls (one per assessment, first repetition)",
        "varied": f"~{n * 2} calls", "nobound": f"~{n * 2} calls",
        "repeat": f"~{3 * (10 + 10 * scenarios)} calls", "llama": f"~{n} local calls (no quota)",
        "analyze": "no model calls",
    }
    for stage in args.stages:
        if stage == "plan":
            print(f"{n} items x {scenarios} scenarios x {reps} repetitions per family")
            for name, cost in plan.items():
                print(f"  {name:8s} {cost}")
        elif stage == "main":
            bench(args.items, "main", SPEC_METHODS + ",su2026-static")
        elif stage == "direct":
            bench(args.items, "main", "llm-direct", "--first-repetition")
        elif stage == "varied":
            bench(args.items, "varied", SPEC_METHODS, "--context-field", "context_varied")
        elif stage == "nobound":
            bench(args.items, "nobound", SPEC_METHODS, "--context-field", "context_no_bound")
        elif stage == "repeat":
            subset = RES / "repeat-items.jsonl"
            RES.mkdir(exist_ok=True)
            run(["scripts/research/repeatability.py", "--subset", str(args.items), str(subset)])
            for k in (1, 2, 3):
                bench(subset, f"repeat-k{k}", "driftwatch,llm-direct", "--first-repetition")
            run(["scripts/research/repeatability.py", *(str(RES / f"repeat-k{k}") for k in (1, 2, 3))])
        elif stage == "llama":
            local = {"DRIFTWATCH_LLM_PROVIDER": "ollama", "DRIFTWATCH_LLM_MODEL": "llama3.1:8b",
                     "DRIFTWATCH_LLM_API_KEY": "", "DRIFTWATCH_LLM_MIN_INTERVAL": "0"}
            bench(args.items, "llama", "driftwatch,driftwatch-no-fresh,driftwatch-no-scope,driftwatch-no-persist",
                  env=local)
        elif stage == "analyze":
            dirs = [d for d in ("main", "varied", "nobound", "llama") if (RES / d / "results.jsonl").exists()]
            for d in dirs:
                run(["scripts/research/score_benchmark.py", str(RES / d)])
            run(["scripts/research/make_tables.py", *(str(RES / d) for d in dirs), "--out", "docs/paper/tables"])
            if (RES / "main").exists():
                run(["scripts/research/privacy_audit.py", str(RES / "main")])
                run(["scripts/research/latency_analysis.py", "--items", str(args.items), "--results", str(RES / "main")])
            print(json.dumps({"analyzed": dirs}))
        else:
            raise SystemExit(f"unknown stage {stage!r}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
