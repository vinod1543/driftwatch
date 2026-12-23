"""Post-hoc cost sensitivity for the isolated four-window integration check only."""

import argparse
import json
from pathlib import Path

from capture_recovery_check import CHECK, endpoint
from compare_recovery import prepare, read_rows
from verify_recovery_check import certificate, inspect_reads, require

from driftwatch.runtime.archive import Archive
from driftwatch.runtime.promql import build_query, freshness_query
from driftwatch.runtime.recovery import EXPERIMENTAL_BATCH, recover


def boundary_check(windows, audit):
    """Reprice observed prefixes only when slot zero was demonstrably unusable.

    The smaller run supplies the exact body size of the redundant query pair.
    Removing an unsuccessful first read leaves the evidence and the remaining
    choices unchanged. No new values or request sequences are simulated.
    """
    short, regular = audit["comparisons"]
    require(short["max_calls"] == 2 and regular["max_calls"] == 6, "Unexpected budgets")
    totals = {}
    for method in ("chronological", "nearest", "selective"):
        removed = matched = calls = size = first_match = 0
        for name, row in windows.items():
            result = regular["cases"][name][method]
            initial = short["cases"][name][method]
            require(result["stop"] == "RESOLVED" and result["calls"] == 2 * len(result["requests"]),
                    "This adjustment requires a resolved sequence of complete read pairs")
            require(initial["calls"] == 2 and initial["requests"] == result["requests"][:1],
                    "Different first read")
            reads = result["requests"]
            calls += result["calls"]
            size += result["body_bytes"]
            archive = audit["audit"][name]["archived"]
            if reads[0]["offset_seconds"] == 0:
                require(row["stamps"][0] == archive["stamps"][0] < 0 and reads[0]["accepted"] == 0,
                        "No observed evidence of a redundant start-of-window query")
                removed += 1
                reads = reads[1:]
                calls -= 2
                size -= initial["body_bytes"]
            ref = audit["references"][name]["telemetry"]
            values, stamps = row["values"].copy(), row["stamps"].copy()
            for n, read in enumerate(reads):
                i = int(read["offset_seconds"] / 5)
                require(read["accepted"] == 1 and values[i] is None, "Unexpected interior lookup")
                values[i], stamps[i] = archive["values"][i], archive["stamps"][i]
                if n == 0:
                    first_match += certificate(values, stamps) == ref
            final = certificate(values, stamps)
            require(final == result["status"], "Repriced evidence changed the answer")
            matched += final == ref
        totals[method] = dict(redundant_pairs=removed, first_pair_matches=first_match,
                              matches=matched, calls=calls, body_bytes=size)
    return totals


def test_batches(windows, audit, url, calls=2, size=4096):
    results = {}
    for name, row in windows.items():
        spec, frozen, _ = prepare(row)
        archive = Archive(url, max_calls=calls, max_bytes=size)
        result = recover(spec, frozen, archive, EXPERIMENTAL_BATCH)
        inspect_reads(row, audit["audit"][name]["archived"], result, EXPERIMENTAL_BATCH, calls, size)
        result["match"] = result["status"] == audit["references"][name]["telemetry"]
        results[name] = result
    return results


def single_span(windows, audit, url):
    """Additional baseline. Buy one contiguous range covering all unobserved slots."""
    results = {}
    for name, row in windows.items():
        require(row["spec"] == CHECK.to_dict(), "Unexpected laboratory check")
        missing = [i for i, (v, t) in enumerate(zip(row["values"], row["stamps"], strict=True))
                   if v is None or t is None]
        start = row["start"]
        left, right = start + 5 * min(missing), start + 5 * max(missing)
        archive = Archive(url, max_calls=2, max_bytes=4096)
        v, s = archive.pair((build_query(CHECK), freshness_query(CHECK)), left, right, 5)
        observed = dict(row, values=row["values"].copy(), stamps=row["stamps"].copy())
        for i in range(min(missing), max(missing) + 1):
            t = start + i * 5
            require(t in v and t in s, "Missing archived pair")
            if i in missing:
                observed["values"][i], observed["stamps"][i] = v[t], s[t] - start
            else:
                require(row["values"][i] == v[t] and row["stamps"][i] == s[t] - start,
                        "Conflict at an already observed point")
        verdict = prepare(observed)[1]["status"]
        require(verdict == certificate(observed["values"], observed["stamps"]),
                "Cannot independently justify the span verdict")
        results[name] = dict(left=left, right=right, status=verdict, calls=archive.calls,
                             body_bytes=archive.bytes, match=verdict == audit["references"][name]["telemetry"])
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--project", help="Also test one contiguous archive range while the lab is running")
    parser.add_argument("--batch", action="store_true", help="Check the post-hoc grouping policy")
    args = parser.parse_args()
    base = args.folder
    windows = read_rows(base / "windows.jsonl")
    audit = json.loads((base / "audit.json").read_text(encoding="utf8"))
    if args.batch and not args.project:
        parser.error("--batch requires the running --project")
    if args.project:
        url = endpoint(args.project, "archive", 9090)
        plan = json.loads((base / "plan.json").read_text(encoding="utf8"))
        require(url == plan["archive"], "Different archive")
        variant = "batch" if args.batch else "span"
        results = (test_batches if args.batch else single_span)(windows, audit, url)
        for name, result in results.items():
            print(variant, name, result["status"], result["calls"], result["body_bytes"], result["match"])
        purpose = "follow-up engineering check" if plan.get("variants") else "post-hoc engineering check"
        report = dict(purpose=purpose, cases=results)
        if args.batch and plan.get("variants"):
            report["six_requests"] = test_batches(windows, audit, url, 6, 16384)
        with (base / f"{variant}.json").open("x", encoding="utf8") as stream:
            json.dump(report, stream, indent=2)
    else:
        output = boundary_check(windows, audit)
        print(json.dumps(output, indent=2))
        with (base / "boundary.json").open("x", encoding="utf8") as stream:
            json.dump(dict(purpose="post-hoc sensitivity only", adjusted=output), stream, indent=2)
