#!/usr/bin/env python3
"""Exercise the acceptance CLI, including its exit status and JSON result."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class GateTest(unittest.TestCase):
    def check_gate(self, search_changes=None, http_changes=None, expected=True):
        search = {
            "assets": 10000, "queries": 300, "exact_queries": 100,
            "near_queries": 100, "negative_queries": 100, "exact_recall_at_1": 100,
            "near_recall_at_10": 90, "negative_false_matches": 1,
            "negative_hits": [{"query": "negative"}], "search_p95_ms": 250,
        }
        http = {
            "queries": 21, "near_queries": 7, "near_recall_at_10": 7, "negative_queries": 7,
            "negative_false_matches": 0, "full_query_p95_ms": 3000, "authenticated_html_smoke": True,
        }
        search.update(search_changes or {})
        http.update(http_changes or {})
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name, report in (("search", search), ("http", http)):
                (root / f"{name}.json").write_text(json.dumps(report))
            command = [sys.executable, str(Path(__file__).with_name("verify-benchmarks.py")),
                       directory, "10000"]
            result = subprocess.run(command, capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, int(not expected), result.stderr)
            self.assertIs(json.loads((root / "acceptance.json").read_text())["passed"], expected)

    def test_inclusive_limits(self):
        self.check_gate()

    def test_malformed_results_still_record_a_failed_verdict(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "search.json").write_text("{")
            command = [sys.executable, str(Path(__file__).with_name("verify-benchmarks.py")),
                       directory, "10000"]
            result = subprocess.run(command, capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 1)
            summary = json.loads((root / "acceptance.json").read_text())
            self.assertFalse(summary["passed"])
            self.assertTrue(summary["errors"])

    def test_regressions_and_incomplete_samples(self):
        for changes in (
            {"exact_recall_at_1": 99}, {"near_recall_at_10": 89},
            {"negative_false_matches": 2, "negative_hits": [{}, {}]},
            {"search_p95_ms": 250.001}, {"search_p95_ms": float("nan")},
            {"exact_queries": 0}, {"near_queries": True}, {"negative_queries": 99},
            {"assets": 9999}, {"queries": 299}, {"negative_hits": []},
        ):
            with self.subTest(changes=changes):
                self.check_gate(search_changes=changes, expected=False)
        for changes in ({"queries": 20}, {"near_queries": 6}, {"near_recall_at_10": 6},
                        {"negative_queries": 6}, {"negative_false_matches": 1},
                        {"full_query_p95_ms": 3000.001},
                        {"authenticated_html_smoke": False}):
            with self.subTest(changes=changes):
                self.check_gate(http_changes=changes, expected=False)


if __name__ == "__main__":
    unittest.main()
