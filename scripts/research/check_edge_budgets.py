"""Check the exact byte boundaries for deterministic fixed-order archive policies."""

import argparse
import json
from pathlib import Path

from capture_edge_recovery import addresses
from compare_recovery import prepare, read_rows
from verify_edge_recovery import compare, require

METHODS = ["selective_batch", "span", "full", "selective", "chronological", "nearest"]


def count_by_cap(cases, calls, size):
    # A policy does not look at the residual budget to choose a different
    # range, and it stops on the first definite answer. Any shorter prefix
    # therefore cannot resolve this window on the same immutable archive.
    return {method: sum(r[method]["match"] and r[method]["calls"] <= calls
                        and r[method]["body_bytes"] <= size for r in cases.values())
            for method in METHODS}


def check(folder, url):
    audit = json.loads((folder / "audit.json").read_text(encoding="utf8"))
    plan = json.loads((folder / "plan.json").read_text(encoding="utf8"))
    windows = read_rows(folder / "windows.jsonl")
    require(plan["run"] == audit["run"] and url == plan["urls"]["archive"], "Different run")
    reference = audit["comparisons"][1]["cases"]
    for comp in audit["comparisons"]:
        for key, row in comp["cases"].items():
            for method, r in row.items():
                require(not r["unsupported"],
                        "Unsupported verdict")
                require(r["status"] == "UNCERTAIN" or r["match"], "Wrong answer")
                require(r["body_bytes"] <= comp["max_bytes"] and r["calls"] <= comp["max_calls"],
                        "Limits exceeded")
                if comp["target"] == "empty":
                    require(r["status"] == "UNCERTAIN" and not r.get("recovered"), "Empty archive resolved")
                else:
                    original = reference[key][method]
                    expected = (original["match"] and original["calls"] <= comp["max_calls"]
                                and original["body_bytes"] <= comp["max_bytes"])
                    require(expected == r["match"], "Prefix prediction differs from observed outcome")
    boundaries = []
    for key, methods in reference.items():
        case = prepare(windows[key])
        for method in METHODS:
            r = methods[method]
            if not r["match"]:
                require(r["stop"] == "CALL_LIMIT", "Unclassified failed lookup")
                continue
            limit = r["body_bytes"]
            for amount in (limit - 1, limit):
                actual = compare(windows[key], case, url, method, 6, amount, audit["references"][key]["primary"])
                expected = r["status"] if amount == limit else "UNCERTAIN"
                require(actual["status"] == expected and actual["body_bytes"] == amount,
                        f"Changed payload or decision for {key} {method} {amount}")
                boundaries.append(dict(case=key, method=method, bytes=amount, status=actual["status"]))
    cutoffs = sorted({1} | {row[m]["body_bytes"] for row in reference.values() for m in METHODS if row[m]["match"]})
    curve = [dict(calls=calls, size=size, counts=count_by_cap(reference, calls, size))
             for calls in (2, 4, 6) for size in cutoffs]
    return dict(boundary_checks=boundaries, curve=curve)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--project", required=True)
    args = p.parse_args()
    result = check(args.folder, addresses(args.project)["archive"])
    with (args.folder / "boundaries.json").open("x", encoding="utf8") as output:
        json.dump(result, output, indent=2)
    print("Verified", len(result["boundary_checks"]), "boundary probes")
