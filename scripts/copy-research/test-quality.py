#!/usr/bin/env python3
"""Focused C2.2c contract regressions without image or database dependencies."""
import unittest

from quality import (accepted, check_gallery, label_collisions, metrics, rank, reconcile,
                     upper_bound)


class QualityTest(unittest.TestCase):
    def test_exact_priority_over_zero_distance_and_exact_only_guard(self):
        gallery = [("a", 31, True), ("b", 31, True), ("c", 31, False)]
        self.assertEqual(rank("c", 31, True, gallery), ([(2, 1), (0, 0), (1, 0)], 3, 1))
        self.assertEqual(rank("c", 31, False, gallery), ([(2, 1)], 1, 1))
        self.assertEqual(rank("d", 31, False, gallery), ([], 0, 0))
        self.assertEqual(rank("d", 31, True, gallery), ([(0, 0), (1, 0)], 2, 2))

    def test_raw_rank_limit_cutoff_boundary_and_return_cap(self):
        gallery = [(f"{i:04}", 31 if i < 110 else 63, True) for i in range(111)]
        ranks, count, ties = rank("outside", 0, True, gallery)
        self.assertEqual((len(ranks), count, ties), (100, 111, 110))
        row = {"ranks": ranks}
        self.assertEqual(accepted(row, 2), [])
        self.assertEqual(accepted(row, 5), ranks[:50])
        self.assertEqual(accepted(row, None), ranks)

    def test_negative_source_leakage_even_if_transformed_digest_is_new(self):
        query = {"id": "x", "expected": None, "source_sha256": "a", "sha256": "b", "kind": "extreme"}
        with self.assertRaisesRegex(ValueError, "gallery leakage"):
            check_gallery([{"sha256": "a"}], [query])
        with self.assertRaisesRegex(ValueError, "wrong ground truth"):
            check_gallery([{"sha256": "a"}, {"sha256": "b"}],
                          [dict(query, expected="b", sha256="c")])

    def test_raster_equivalence_and_wrong_first_are_separate_from_recall(self):
        specs = [
            {"kind": "extreme", "raster": "same", "expected": "a", "work": "a"},
            {"kind": "extreme", "raster": "same", "expected": "b", "work": "b"},
            {"kind": "full-png", "raster": "same", "expected": "b", "work": "b"},
            {"kind": "extreme", "raster": "same", "expected": None, "work": "c"},
        ]
        label_collisions(specs)
        self.assertEqual([row["raster_targets"] for row in specs], [["a", "b"], ["a", "b"], [], ["a", "b"]])
        tied = {"eligible": True, "ranks": [(0, -1), (1, -1)]}
        result = metrics([(specs[1], tied, 1)], 5)
        self.assertEqual((result["wrong_first"], result["recall_10"], result["top_tied"],
                          result["known_raster_ambiguity_accepted"]), (1, 1, 1, 1))

    def test_abstention_errors_and_false_hits_retain_the_requested_denominator(self):
        rows = [{"eligible": False, "ranks": []},
                {"eligible": True, "ranks": [(0, -6)]},
                {"eligible": True, "ranks": [(0, -5)]},
                {"error": "parser failure"}]
        result = metrics([({}, row, None) for row in rows], 5)
        self.assertEqual([result[key] for key in ("requested", "empty_raw", "below_cutoff",
                                                 "accepted", "false_hits", "errors")],
                         [4, 1, 1, 1, 1, 1])
        self.assertAlmostEqual(upper_bound(0, 96), 1 - .05 ** (1 / 96))
        self.assertAlmostEqual(upper_bound(3, 96), .07879, places=4)

    def test_reconciliation_rejects_missing_duplicate_and_relabelled_rows(self):
        spec = {"cohort": "tuning", "id": "1-extreme", "sha256": "a"}
        reconcile([spec], [spec])
        for rows in ([], [spec, spec], [dict(spec, sha256="b")], [dict(spec, cohort="validation")]):
            with self.assertRaisesRegex(ValueError, "missing or changed"):
                reconcile([spec], rows)


if __name__ == "__main__":
    unittest.main()
