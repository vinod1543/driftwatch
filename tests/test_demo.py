import json
import os
from pathlib import Path
import subprocess
import sys
import unittest


class SyntheticOfflineDemoTests(unittest.TestCase):
    def test_demo_runs_reproducibly_from_another_working_directory(self) -> None:
        root = Path(__file__).parents[1]
        script = root / "examples" / "synthetic_offline_demo" / "run_demo.py"
        fixture_dir = script.parent
        fixture_paths = sorted(fixture_dir.glob("*.csv"))
        before = {path: path.read_bytes() for path in fixture_paths}
        environment = os.environ.copy()
        environment.pop("PYTHONPATH", None)

        runs = []
        with subprocess.Popen(
            [sys.executable, str(script)],
            cwd=Path(__file__).parent,
            env=environment,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        ) as process:
            stdout, stderr = process.communicate()
        self.assertEqual(process.returncode, 0, stderr)
        runs.append(stdout.strip())

        completed = subprocess.run(
            [sys.executable, str(script)],
            cwd=Path(os.environ.get("TEMP", str(root))),
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        runs.append(completed.stdout.strip())

        self.assertEqual(runs[0], runs[1])
        report = json.loads(runs[0])
        self.assertEqual(report["aggregate_status"], "SUPPORTED")
        self.assertEqual(
            report["aggregation_rule_version"], "conservative-unanimous-v1"
        )
        self.assertEqual(report["assumption_id"], "TEST SYNTHETIC ASSUMPTION")
        self.assertEqual(report["evidence_bundle_id"], "TEST SYNTHETIC BUNDLE")
        self.assertEqual(report["search_ids"], ["TEST SYNTHETIC SEARCH"])
        self.assertEqual(report["evidence_ids"], ["TEST SYNTHETIC EVIDENCE"])
        self.assertEqual(report["annotation_ids"], ["TEST SYNTHETIC ANNOTATION"])
        self.assertEqual(before, {path: path.read_bytes() for path in fixture_paths})
