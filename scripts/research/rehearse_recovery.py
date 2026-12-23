"""Run the coordinator with a loopback stub and two explicitly artificial software cases."""

import json
import sys
from pathlib import Path

from independent_recovery import ROOT, lock, run, save

sys.path.insert(0, str(ROOT / "tests"))
from test_recovery import archive_server, fixture  # noqa: E402


def demo(folder):
    folder.mkdir(parents=True, exist_ok=False)
    plan = dict(mode="rehearsal", intake="external", study="Software practice only", population="Invented nine-point examples",
                sampling="Two unit-test cases from one fixture", protocol_reference="No study approval",
                provenance="Test fixture only", budget_rationale="Checks two fixed request caps",
                effect_floor="No claim", safety_rule="Unexpected evidence fails the test",
                stopping_rule="Stop after the two fixtures", seed=177, operator="test-operator",
                reviewer_a="test-A", reviewer_b="test-B", adjudicator="test-C", block_count=1,
                cases=[], budgets=[dict(max_calls=2, max_bytes=4096), dict(max_calls=6, max_bytes=4096)])
    observations = []
    for index, start in enumerate([1000, 2000]):
        spec, source, _ = fixture()
        check = spec.to_dict()
        check["assumption_text"] = "PRACTICE ONLY. Gauge stays at or below one job."
        row = dict(id=f"sample-{index}", deployment="test-host", spec=check, start=start)
        plan["cases"].append(dict(row, block="test-block", source_decision="software-fixture"))
        reference = [0, 0, 0, 2, 2, 2 if not index else 0, 0, 0, 0]
        observations.append(dict(row, live_source="test-live", archive_snapshot="test-archive",
                                 values=[source.values.get(1000+i*15) for i in range(9)],
                                 stamps=[i*15 if 1000+i*15 in source.values else None for i in range(9)],
                                 witness=dict(source="test-witness", values=reference, stamps=list(range(0, 121, 15))),
                                 ledger=dict(source="test-ledger", values=reference)))
    save(folder / "plan.json", plan)
    with (folder / "observations.jsonl").open("x", encoding="utf8") as stream:
        for r in observations:
            stream.write(json.dumps(r) + "\n")
    workspace = folder / "session"
    lock(workspace, folder / "plan.json")

    def point(t, raw):
        if raw:
            return t
        return 2 if t in (1045, 1060, 1075, 2045, 2060) else 0

    with archive_server(point) as (url, _):
        save(folder / "endpoints.json", {"test-archive": dict(deployment="test-host",
                                                              live="http://127.0.0.1:1", archive=url)})
        run(workspace, folder / "observations.jsonl", folder / "endpoints.json")
    return workspace


if __name__ == "__main__":
    print(demo(Path(sys.argv[1])))
