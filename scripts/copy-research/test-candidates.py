#!/usr/bin/env python3
"""Check threshold isolation and attribution semantics for the C2.3 experiment."""
import unittest

from candidates import calibrate, decisions, summarize_trial, validate_ranks


class CandidateTest(unittest.TestCase):
    def test_calibration_uses_only_tuning_extreme_negatives(self):
        specs = [dict(id=str(i), cohort="tuning", kind="extreme", expected=None) for i in range(95)]
        rows = [{"ranks": [[0, -(i + 8)]]} for i in range(95)]
        excluded = [dict(specs[0], cohort="validation"), dict(specs[0], kind="tiny-png"),
                    dict(specs[0], expected="same")]
        data = calibrate(specs + excluded, rows + [{"ranks": [[0, 0]]}] * len(excluded))
        self.assertEqual((data["cutoff"], data["limiting_queries"]), (7, ["0"]))
        with self.assertRaisesRegex(ValueError, "all 95"):
            calibrate(specs[1:], rows[1:])

    def test_zero_distance_negative_forces_no_perceptual_returns(self):
        specs = [dict(id=str(i), cohort="tuning", kind="extreme", expected=None) for i in range(95)]
        rows = [{"ranks": [[0, 0]]}] + [{"ranks": []}] * 94
        self.assertEqual(calibrate(specs, rows)["cutoff"], -1)

    def test_tie_abstention_is_distinct_from_no_hits_and_known_ambiguity(self):
        tied = {"ranks": [[0, -1], [1, -1]], "top_ties": 2}
        unique = {"ranks": [[1, -1]], "top_ties": 1}
        empty = {"ranks": [], "top_ties": 0}
        sample = [({"raster_source_count": 2}, tied, 1),
                  ({"raster_source_count": 2}, unique, 1),
                  ({}, unique, 0), ({}, unique, None), ({}, empty, None)]
        report = decisions(sample, 1)
        self.assertEqual((report["no_result"], report["tied_abstention"], report["assigned"]),
                         (1, 1, 3))
        self.assertEqual((report["known_raster_ambiguity"], report["known_raster_ambiguity_assigned"],
                          report["wrong_first"], report["false_hits"], report["precision"]),
                         (2, 1, 1, 1, 1/3))

    def test_precision_uses_positive_and_negative_first_results_in_the_same_cell(self):
        cell = {"cohort": "validation", "stratum": "vessel", "kind": "extreme"}
        specs = [dict(cell, expected="a"), dict(cell, expected="b"), dict(cell, expected=None)]
        row = {"eligible": True, "ranks": [[0, 0], [1, 0]], "top_ties": 2}
        report, = summarize_trial(specs, [row] * 3, [{"sha256": "a"}, {"sha256": "b"}],
                                  {"test": 0}, True)
        self.assertEqual((report["precision"], report["positive"]["recall_10"],
                          report["positive"]["wrong_first"], report["negative"]["false_hits"]),
                         (1/3, 2, 1, 1))
        self.assertEqual(report["unique_first"]["assigned"], 0)

    def test_rank_validation_checks_exact_scores_truncation_and_deterministic_order(self):
        row = {"id": "fixture", "sha256": "a", "eligible": True, "eligible_count": 2,
               "top_ties": 2, "ranks": [[0, 0], [1, 0]], "extract_ns": 1,
               "retrieve_ns": 2, "local_ns": 3}
        validate_ranks(row, ["a", "b"], "rgb")
        for malformed in (dict(row, ranks=[[0, 1], [1, 0]]),
                          dict(row, ranks=row["ranks"][::-1]), dict(row, ranks=[[0, 0]]),
                          dict(row, top_ties=3), dict(row, eligible=False),
                          dict(row, local_ns=2)):
            with self.assertRaisesRegex(ValueError, "invalid raw ranking"):
                validate_ranks(malformed, ["a", "b"], "rgb")


if __name__ == "__main__":
    unittest.main()
