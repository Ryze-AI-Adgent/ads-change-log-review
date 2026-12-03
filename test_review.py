import json
from pathlib import Path
import subprocess
import sys
import unittest


class ChangeLogTest(unittest.TestCase):
    def run_cli(self, approvals="examples/approvals.csv"):
        return subprocess.run(
            [sys.executable, "-B", "review.py", "examples/actions.csv", approvals,
             "examples/incidents.csv", "examples/daily.csv"],
            cwd=Path(__file__).parent, capture_output=True, text=True,
        )

    def test_account_scope_and_authorization(self):
        result = self.run_cli()
        self.assertEqual(result.returncode, 1, result.stderr)
        report = json.loads(result.stdout)
        reversals = report["reversals"]
        self.assertEqual([r["reversal_id"] for r in reversals], ["alpha:A2", "alpha:A3"])
        self.assertEqual([r["exposure_hours"] for r in reversals], [3, 2])
        self.assertEqual(reversals[0]["competing_event_ids"], ["outage-1"])
        self.assertEqual(reversals[1]["competing_event_ids"], [])
        self.assertEqual(reversals[0]["daily_metrics"][0]["conversions"], "8")
        self.assertTrue(all(r["causal_verdict"] is None for r in reversals))
        labels = {row["action_id"]: row["authorization"] for row in report["actions"] if row["account"] == "alpha"}
        self.assertEqual(labels, {"A1": "MATCHED", "A2": "UNKNOWN", "A3": "MISMATCH"})

    def test_missing_approval_input(self):
        result = self.run_cli("examples/missing.csv")
        self.assertEqual(result.returncode, 2)
        self.assertIn("missing.csv", result.stderr)
        self.assertEqual(result.stdout, "")
