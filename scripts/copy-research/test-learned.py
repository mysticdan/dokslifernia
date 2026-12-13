#!/usr/bin/env python3
"""Focused C2.2 harness tests using generated data and synthetic descriptors."""
import gzip
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import learned
import numpy as np
import torch
from PIL import Image

from summarize import validate_rows


class LearnedTests(unittest.TestCase):
    def test_preprocess_uses_exif_rgb_and_imagenet_normalization(self):
        sample = Image.new("RGB", (2, 1))
        sample.putdata([(255, 0, 0), (0, 0, 255)])
        exif = sample.getexif()
        exif[274] = 6  # 90 degrees clockwise.
        encoded = io.BytesIO()
        sample.save(encoded, format="PNG", exif=exif)
        batch = learned.preprocess(encoded.getvalue())
        self.assertEqual(tuple(batch.shape), (1, 3, 320, 320))
        self.assertEqual(batch.dtype, torch.float32)
        denormalized = batch.numpy()[0] * learned.STD + learned.MEAN
        np.testing.assert_allclose(denormalized[:, 0, 160], [1, 0, 0], atol=1e-6)
        np.testing.assert_allclose(denormalized[:, -1, 160], [0, 0, 1], atol=1e-6)

    def test_rank_uses_cosine_ties_and_no_exact_override(self):
        detector = learned.SSCD(None, None)
        detector.embeddings = np.array([[0, 1], [1, 0], [1, 0], [-1, 0]], dtype=np.float32)
        query = np.array([1, 0], dtype=np.float32)
        self.assertEqual(detector.rank({"sha256": "exact"}, query, {}),
                         [[1, 1.0], [2, 1.0], [0, 0.0], [3, -1.0]])

    def test_rejects_unverified_weights_before_loading_torchscript(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "wrong.pt"
            path.write_bytes(b"wrong")
            with patch.object(learned.torch.jit, "load") as load:
                with self.assertRaisesRegex(ValueError, "checkpoint size or digest"):
                    learned.load_model(path)
                load.assert_not_called()

    def test_descriptor_rejects_non_unit_and_invalid_outputs(self):
        shape = (1, learned.MODEL["dimensions"])
        with patch.object(learned, "fixture_bytes", return_value=b""), \
             patch.object(learned, "preprocess", return_value=None):
            for output in (torch.zeros(shape), torch.full(shape, float("nan"))):
                detector = learned.SSCD(None, lambda _: output)
                with self.assertRaisesRegex(ValueError, "finite unit descriptor"):
                    detector.describe({})
            detector = learned.SSCD(None, lambda _: torch.ones(2))
            with self.assertRaisesRegex(ValueError, "output type or shape"):
                detector.describe({})

    def test_changed_model_revision_and_rows_are_rejected(self):
        revision = "a" * 40
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            for name in learned.RAW:
                with gzip.open(folder / name, "wt") as stream:
                    stream.write("{}\n")
            metadata = {
                "model": learned.MODEL, "source_revision": revision,
                "raw_sha256": {name: learned.sha256_file(folder / name) for name in learned.RAW},
            }
            output = folder / "summary.json"
            with patch.object(learned, "frozen_plan", return_value=({}, "frozen")), \
                 patch.object(learned, "summarize") as summarize:
                for change in ({"source_revision": "b" * 40}, {"model": {"sha256": "wrong"}}):
                    (folder / "run.json").write_text(json.dumps(metadata | change))
                    with self.assertRaisesRegex(ValueError, "source revision or model"):
                        learned.verify_and_summarize(folder, "nga", folder, revision, output)
                (folder / "run.json").write_text(json.dumps(metadata))
                (folder / learned.RAW[1]).write_bytes(b"replacement rows")
                with self.assertRaisesRegex(ValueError, "raw result digest"):
                    learned.verify_and_summarize(folder, "nga", folder, revision, output)
                summarize.assert_not_called()
                self.assertFalse(output.exists())

    def test_cosine_rows_reject_missing_nonfinite_and_misordered_ranks(self):
        plan = {"seed": 7, "index": [{"sha256": "a"}, {"sha256": "b"}],
                "cohorts": {"stress": [{"id": "q", "sha256": "q", "kind": "crop"}]}}
        index = [{"sha256": key, "extract_ns": 1} for key in ("a", "b")]
        first = {"id": "q", "sha256": "q", "cohort": "stress", "trial": "first-pass",
                 "extract_ns": 1, "retrieve_ns": 1, "local_ns": 3, "ranks": [[0, 0.5], [1, 0.5]]}
        repeat = dict(first, trial="warm-repeat")
        validate_rows(plan, [first, repeat], index, "sscd", cosine=True)
        for ranks in ([[0, 0.5]], [[0, float("nan")], [1, 0.5]], [[1, 0.5], [0, 0.5]]):
            with self.subTest(ranks=ranks), self.assertRaisesRegex(ValueError, "invalid ranking"):
                validate_rows(plan, [dict(first, ranks=ranks), repeat], index, "sscd", cosine=True)


if __name__ == "__main__":
    unittest.main()
