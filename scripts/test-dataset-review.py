#!/usr/bin/env python3
"""Private review queue and exact-rendition tests with generated fixtures."""
import csv
import importlib.util
import json
import os
import struct
import tempfile
import unittest
import zlib
from pathlib import Path

SCRIPT = Path(__file__).resolve().with_name("dataset-review.py")
SPEC = importlib.util.spec_from_file_location("dataset_review", SCRIPT)
review = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(review)
MANIFEST = SCRIPT.parents[1] / "datasets/c2-3b/c2-3b-candidates.json"


def png(value):
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data)))

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 2, 2, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes([0, *([value] * 6)]) * 2))
            + chunk(b"IEND", b""))


class ReviewTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.manifest_path = MANIFEST
        self.manifest, self.sha = review.read_json(self.manifest_path)

    def use_generated_manifest(self):
        candidates = []
        for i in range(3):
            url = f"https://example.invalid/item/{i}"
            data = review.row(str(i), f"Generated fixture {i}", url, f"fixture-{i}", url,
                              [2, 2], "test", "test rights lead", url, "test")
            candidates.append(dict(data, candidate_id=f"fixture:{i}", source="fixture",
                                   snapshot="generated-test", stratum="fixture",
                                   media_type="presumed-photograph", decision="pending",
                                   review_reference=None, work_group=None, copy_relation=None,
                                   role=None, selected_rendition=None))
        self.manifest_path = self.root / "fixture-manifest.json"
        review.write_json(self.manifest_path, {
            "schema": review.SCHEMA, "seed": 1, "snapshots": [{"key": "generated-test"}],
            "candidates": candidates,
        })
        self.manifest, self.sha = review.read_json(self.manifest_path)

    def packet(self, name="packet", limit=1, resume=()):
        path = self.root / name
        review.review(self.manifest_path, path, limit, resume)
        return path

    def supplied(self, packet):
        return review.read_packets([packet], self.manifest, self.sha)[0]

    def save(self, packet, rows):
        with (packet / "review.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, review.FIELDS)
            writer.writeheader()
            writer.writerows(rows)

    def example_approval(self, row, i=0, **fields):
        # This tests validation only, with a generated PNG and example.invalid evidence.
        file = f"generated-{i}.png"
        data = png(i)
        (self.root / file).write_bytes(data)
        return dict(row, decision="approved", review_reference="synthetic fixture record",
                    decision_reason="generated for automated tests", reviewed_utc="2026-12-14T12:00:00Z",
                    item_rights_evidence="https://example.invalid/media-rights",
                    rights_basis="test evidence", credit="generated fixture",
                    confirmed_license="CC0", rights_reviewed="true", non_person_approved="true",
                    selected_rendition_id=f"generated-v{i}", selected_filename=file,
                    selected_rendition_url=f"https://example.invalid/{file}",
                    width="2", height="2", bytes=str(len(data)), format="png",
                    selected_sha256=review.digest(data), media_type="photograph",
                    stratum="fixture", work_group=f"family-{i}", **fields)

    def test_complete_queue_reproducible_distinct_and_photography_first(self):
        packets = []
        for i in range(4):
            packets.append(self.packet(f"batch-{i}", 100, packets))
        no_packet = self.packet("finished", 100, packets)
        self.assertFalse(no_packet.exists())
        rows, _ = review.read_packets(packets, self.manifest, self.sha)
        self.assertEqual(len(rows), 393)
        self.assertEqual({r["decision"] for r in rows.values()}, {"pending"})
        self.assertTrue(all(c["media_type"] == "presumed-photograph"
                            for c in review.ranked_candidates(self.manifest)[:354]))
        self.assertEqual(self.supplied(packets[0]), self.supplied(self.packet("replay", 100)))
        self.assertEqual((packets[0].stat().st_mode & 0o777), 0o700)

    def test_legacy_offset_resumes_original_packet(self):
        legacy = self.root / "legacy"
        legacy.mkdir()
        candidates = review.ranked_candidates(self.manifest, photographs_first=False)[:100]
        with (legacy / "review.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, ("candidate_id", "manifest_sha256", "decision"))
            writer.writeheader()
            writer.writerows(dict(candidate_id=c["candidate_id"], manifest_sha256=self.sha,
                                  decision="pending") for c in candidates)
        new = self.supplied(self.packet(resume=[legacy]))
        self.assertFalse(new.keys() & {c["candidate_id"] for c in candidates})

    def test_packet_refuses_changed_manifest_and_edited_membership(self):
        path = self.packet()
        with self.assertRaisesRegex(ValueError, "issued batch"):
            review.read_packets([path], self.manifest, "wrong")
        with self.assertRaisesRegex(ValueError, "invalid review binding"):
            review.read_packets([path, path], self.manifest, self.sha)
        row, = self.supplied(path).values()
        self.save(path, [dict(row, candidate_id="forged")])
        with self.assertRaisesRegex(ValueError, "issued batch"):
            self.supplied(path)

    def test_pending_and_incomplete_approval_are_excluded(self):
        self.use_generated_manifest()
        path = self.packet()
        with self.assertRaisesRegex(ValueError, "no explicitly approved"):
            review.cohort(self.manifest_path, [path], self.root, self.root / "cohort.json", "dev", SCRIPT)
        row, = self.supplied(path).values()
        decision = self.example_approval(row, role="development-positive", copy_relation="original")
        for a, message in (
            (dict(decision, decision="pending"), "role"),
            (dict(decision, non_person_approved=""), "incomplete rights"),
            (dict(decision, rights_basis=""), "incomplete rights"),
            (dict(decision, item_rights_evidence="file:///a"), "HTTPS"),
            (dict(decision, width="8193"), "staging bounds"),
            (dict(decision, reviewed_utc="2026-12-14"), "dated human"),
        ):
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                review.decision(a, {})

    def test_family_roles_and_copy_links(self):
        self.use_generated_manifest()
        path = self.packet(limit=3)
        a, b, c = (dict(row, source="test") for row in self.supplied(path).values())
        first = self.example_approval(a, 1, role="development-positive", copy_relation="original")
        variant = self.example_approval(b, 2, role="development-variant", copy_relation="same-copy",
                                        related_candidate_id=a["candidate_id"], relation_evidence="test")
        negative = self.example_approval(c, 3, role="development-negative", copy_relation="independent",
                                         related_candidate_id=a["candidate_id"], relation_evidence="test")
        variant["work_group"] = first["work_group"]
        items = {r["candidate_id"]: r for r in (first, variant, negative)}
        review.check_families(items)
        with self.assertRaisesRegex(ValueError, "duplicate exact rendition"):
            review.check_families(items, {first["selected_sha256"]})
        negative["work_group"] = first["work_group"]
        with self.assertRaisesRegex(ValueError, "overlapping roles"):
            review.check_families(items)
        negative["work_group"] = "independent-family"
        variant["selected_sha256"] = first["selected_sha256"]
        with self.assertRaisesRegex(ValueError, "duplicate exact rendition"):
            review.check_families(items)
        variant["selected_sha256"] = "3" * 64
        variant["related_candidate_id"] = "absent"
        with self.assertRaisesRegex(ValueError, "selected original"):
            review.check_families(items)

    @unittest.skipUnless(os.getenv("DOKSLIFERNIA_TEST_BENCHMARK"), "set benchmark for decoder integration")
    def test_freeze_with_exact_bytes_and_reject_wrong_probe_input(self):
        self.use_generated_manifest()
        benchmark = Path(os.environ["DOKSLIFERNIA_TEST_BENCHMARK"]).resolve()
        path = self.packet()
        row, = self.supplied(path).values()
        approval = self.example_approval(row, role="development-positive", copy_relation="original")
        self.save(path, [approval])
        output = self.root / "first.json"
        review.cohort(self.manifest_path, [path], self.root, output, "dev", benchmark)
        second = self.root / "second.json"
        review.cohort(self.manifest_path, [path], self.root, second, "dev", benchmark)
        self.assertEqual(output.read_bytes(), second.read_bytes())
        payload = json.loads(output.read_bytes())
        self.assertEqual(payload["schema"], review.COHORT_SCHEMA)
        self.assertEqual(payload["items"][0]["selected_sha256"], approval["selected_sha256"])
        self.assertNotIn("entries", payload)
        for fields, message in (({"width": "3"}, "differ"),
                                ({"width": "481"}, "axis limit"),
                                ({"selected_sha256": "2" * 64}, "probe failed")):
            with self.subTest(fields=fields), self.assertRaisesRegex(ValueError, message):
                review.check_rendition(dict(approval, **fields), self.root, benchmark)
        external_directory = tempfile.TemporaryDirectory()
        self.addCleanup(external_directory.cleanup)
        outside = Path(external_directory.name) / "outside.png"
        outside.write_bytes(png(0))
        (self.root / "link.png").symlink_to(outside)
        with self.assertRaisesRegex(ValueError, "inside private staging"):
            review.check_rendition(dict(approval, selected_filename="link.png"), self.root, benchmark)


if __name__ == "__main__":
    unittest.main()
