#!/usr/bin/env python3
"""Exercise the acceptance CLI, including its exit status and JSON result."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from uuid import UUID

from external_dataset import CATALOG, RIGHTS, digest, http_sample, index_items, query_specs, rendition
from external_results import ALGORITHM, CUTOFF, binomial_upper, verify_external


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


class ExternalGateTest(unittest.TestCase):
    revision = "a" * 40

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        items = []
        roles = (["tuning-positive", "tuning-negative"] + ["validation-positive"] * 10
                 + ["validation-negative"] * 100 + ["index"] * 89)
        for n, role in enumerate(roles, start=1000000):
            image = str(UUID(int=n))
            items.append({"object": str(n), "image": image, "sha256": digest(str(n).encode()),
                          "title": "Test fixture record", "work_group": f"test-{n}",
                          "stratum": "test", "role": role, "source_url": rendition(image),
                          "rights_url": RIGHTS, "license": "CC0", "rights_reviewed": True,
                          "non_person_approved": True, "review_reference": "test fixture only"})
        self.plan = {"version": 1, "mode": "approved", "seed": "test-seed",
                     "catalog_commit": CATALOG, "review_sha256": ["1" * 64], "items": items,
                     "sampling": "test fixture only"}
        self.rebuild()

    def dump(self, name, data):
        payload = json.dumps(data).encode()
        (self.root / name).write_bytes(payload)
        return digest(payload)

    def rebuild(self):
        plan_sha = self.dump("external.json", self.plan)
        for cohort in ("tuning", "validation"):
            queries = []
            for id_, (item, kind) in query_specs(self.plan, cohort).items():
                if kind in {"exact", "negative"}:
                    file = f"images/{item['image']}.jpg"
                    sha = item["sha256"]
                else:
                    extension = "jpg" if kind in {"jpeg", "resize-jpeg", "extreme"} else "png"
                    file = f"queries-{cohort}/{id_}.{extension}"
                    sha = digest(id_.encode())
                queries.append({"id": id_, "kind": kind, "file": file, "sha256": sha,
                                "expected": item["sha256"] if kind != "negative" else None})
            sha = self.dump(f"queries-{cohort}.json", {"plan_sha256": plan_sha, "rows": queries})
        self.queries = queries
        self.context = {"cohort": "validation", "plan_sha256": plan_sha,
                        "queries_sha256": sha, "revision": self.revision}
        self.index = sorted(item["sha256"] for item in index_items(self.plan))
        self.rows = []
        missed = set()
        for query in queries:
            kind = query["kind"]
            hits = ([{"sha256": query["expected"], "distance": 0}] if query["expected"] else [])
            distance = 0
            # One miss in each near class and one false match at the inclusive limits.
            if kind in {"resize", "jpeg", "resize-jpeg"} and kind not in missed:
                hits, distance = [], 6
                missed.add(kind)
            if kind == "negative" and kind not in missed:
                hits = [{"sha256": self.index[0], "distance": 5}]
                missed.add(kind)
            self.rows.append({"id": query["id"], "sha256": query["sha256"], "ms": 250,
                              "matches": hits, "perceptual": True,
                              "target_distance": distance if query["expected"] else None,
                              "target_eligible": True if query["expected"] else None})

    def raw(self, http_ms=3000):
        self.dump("search.json", {**self.context, "assets": 100, "rows": self.rows,
                                  "algorithm": ALGORITHM, "cutoff": CUTOFF,
                                  "index_sha256": digest("\n".join(self.index).encode())})
        by_id = {row["id"]: row for row in self.rows}
        sample = [by_id[row["id"]] for row in http_sample(self.queries, self.plan["seed"])
                  if row["id"] in by_id]
        self.dump("http.json", {**self.context, "rows": [{**row, "ms": http_ms} for row in sample]})

    def verify(self):
        return verify_external(self.root, self.root, "validation", self.revision, 100)

    def test_external_inclusive_quality_and_latency_with_undersized_index(self):
        self.raw()
        result = self.verify()
        self.assertEqual(result["status"], "BLOCKED")
        self.assertFalse(result["errors"])
        self.assertEqual(result["metrics"]["jpeg"]["recall_at_10"]["hits"], 9)
        self.assertEqual(result["metrics"]["negative"]["observed_fraction"], .01)
        self.assertEqual(result["latency"]["full_query"]["p95_ms"], 3000)
        self.assertAlmostEqual(binomial_upper(0, 96), .030724, places=5)
        self.assertAlmostEqual(binomial_upper(0, 300), .009936, places=6)
        self.assertGreater(binomial_upper(1, 100), .01)

    def test_external_failures_cannot_improve_the_denominator_or_latency(self):
        self.rows[0] = {"id": self.rows[0]["id"], "sha256": self.rows[0]["sha256"], "error": "test error"}
        self.raw(http_ms=3000.1)
        result = self.verify()
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(result["metrics"]["exact"]["queries"], 10)
        self.assertIsNone(result["metrics"]["exact"]["recall_at_1"]["fraction"])
        self.assertIsNone(result["latency"]["search"]["p95_ms"])
        self.assertEqual(result["search_failed"], [self.rows[0]["id"]])

    def test_external_rejects_missing_rows_and_nonfinite_numbers(self):
        self.rows[0]["ms"] = float("nan")
        self.raw()
        with self.assertRaisesRegex(ValueError, "invalid latency"):
            self.verify()
        self.rows.pop()
        self.raw()
        with self.assertRaisesRegex(ValueError, "incomplete raw query rows"):
            self.verify()

    def test_external_rejects_shared_groups_and_unapproved_items(self):
        with self.subTest("shared group"):
            self.plan["items"][1]["work_group"] = self.plan["items"][2]["work_group"]
            self.rebuild()
            with self.assertRaisesRegex(ValueError, "duplicate work_group"):
                self.verify()
        with self.subTest("unapproved item"):
            self.plan["items"][1]["non_person_approved"] = False
            self.rebuild()
            with self.assertRaisesRegex(ValueError, "lacks explicit"):
                self.verify()


if __name__ == "__main__":
    unittest.main()
