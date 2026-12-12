#!/usr/bin/env python3
"""Check that yank warnings and incomplete lookups remain visible together."""

import importlib.util
from pathlib import Path
import tempfile
import unittest


spec = importlib.util.spec_from_file_location("check_cargo_yanks", Path(__file__).with_name("check-cargo-yanks.py"))
yanks = importlib.util.module_from_spec(spec)
spec.loader.exec_module(yanks)


class YankTest(unittest.TestCase):
    def test_reports_yank_and_marks_missing_versions_or_lookup_errors_incomplete(self):
        with tempfile.TemporaryDirectory() as directory:
            lock = Path(directory) / "Cargo.lock"
            lock.write_text("".join(f'[[package]]\nname = "{name}"\nversion = "1.0.0"\n'
                                    f'source = "{yanks.CRATES_IO}"\nchecksum = "fixture"\n'
                                    for name in ("checked", "missing", "unavailable")))

            def lookup(name):
                if name == "unavailable":
                    raise TimeoutError("registry timed out")
                if name == "missing":
                    return {}
                return {"1.0.0": {"cksum": "fixture", "yanked": True}}

            result = yanks.check(lock, lookup)
            self.assertEqual(result["status"], "INCOMPLETE")
            self.assertEqual(result["checked"], 1)
            self.assertEqual(result["expected"], 3)
            self.assertEqual(result["yanked"], ["checked 1.0.0"])
            self.assertEqual(len(result["errors"]), 2)
            self.assertIn("registry timed out", result["errors"][1])

            complete = yanks.check(lock, lambda _: {"1.0.0": {"cksum": "fixture", "yanked": False}})
            self.assertEqual(complete["status"], "COMPLETE")
            self.assertEqual(complete["checked"], 3)


if __name__ == "__main__":
    unittest.main()
