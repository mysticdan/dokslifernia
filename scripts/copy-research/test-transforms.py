#!/usr/bin/env python3
"""Check frozen transform row association and uncertainty helpers."""
import tempfile
import unittest
from pathlib import Path

from fixtures import digest
from transforms import CELLS, bind_renders, check_erasure, paired, wilson


class TransformTests(unittest.TestCase):
    def test_frozen_shape_order_and_digest(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "transforms").mkdir()
            original = {"width": 7, "height": 5, "work": "work", "stratum": "test",
                        "cohort": "validation", "expected": None, "source_sha256": "source"}
            renders = []
            for cell in CELLS:
                extension = "jpg" if cell.endswith("-jpeg") else "png"
                file = f"transforms/work-{cell}.{extension}"
                (root / file).write_bytes(b"fixture")
                renders.append({"source": "work", "observation": {
                    "kind": cell, "file": file, "sha256": digest(b"fixture"),
                    "raster": "f" * 64, "width": 5 if cell == "squeeze" else 7,
                    "height": 5, "bytes": 7,
                }})
            rows = bind_renders(root, {"work": original}, renders)
            self.assertEqual(len(rows), len(CELLS))
            self.assertTrue(all(row["expected"] is None for row in rows))
            with self.assertRaisesRegex(ValueError, "missing or reordered"):
                bind_renders(root, {"work": original}, renders[::-1])
            (root / renders[0]["observation"]["file"]).write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "digest changed"):
                bind_renders(root, {"work": original}, renders)

    def test_pairing_retains_discordances_and_rejects_other_families(self):
        a = {"a": True, "b": False, "c": True, "d": True}
        b = {"a": True, "b": True, "c": False, "d": False}
        self.assertEqual(paired(a, b), {"wins": 2, "losses": 1, "paired_difference": 0.25})
        with self.assertRaisesRegex(ValueError, "different work"):
            paired(a, {"z": True})

    def test_erasure_can_include_other_shared_template_sources(self):
        rows = [dict(kind="occlude", stratum="collision", expected=target, raster="same",
                     raster_targets=["target-a", "target-b", "template"])
                for target in ("target-a", "target-b")]
        check_erasure(rows)
        with self.assertRaisesRegex(ValueError, "did not erase"):
            check_erasure([rows[0], dict(rows[1], raster="different")])

    def test_wilson_endpoints(self):
        self.assertAlmostEqual(wilson(0, 100)[1], 0.037, places=3)
        self.assertAlmostEqual(wilson(100, 100)[0], 0.963, places=3)
        self.assertAlmostEqual(wilson(50, 100)[0], 1 - wilson(50, 100)[1])


if __name__ == "__main__":
    unittest.main()
