#!/usr/bin/env python3
"""Exercise inventory and CycloneDX validation used by the candidate packager."""

import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest


spec = importlib.util.spec_from_file_location("release_bundle", Path(__file__).with_name("release-bundle.py"))
bundle = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bundle)


class PackagingTest(unittest.TestCase):
    def test_incomplete_inventory_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            log = Path(directory) / "build.log"
            artifacts = [{"reason": "compiler-artifact", "package_id": name} for name in ("crate-a", "crate-b")]
            log.write_text("\n".join(map(json.dumps, artifacts)))
            compiled, _ = bundle.compiled_packages(log)
            with self.assertRaisesRegex(ValueError, "compiled packages missing from SBOMs: .*crate-b"):
                bundle.check_inventory(compiled, {"crate-a"})
            bundle.check_inventory(compiled, {"crate-a", "crate-b", "native-library"})

    def test_invalid_metadata_rejected_by_schema(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.cdx.json"
            bom = {"bomFormat": "CycloneDX", "specVersion": "1.5", "version": 1,
                   "metadata": {"component": {"type": "application", "name": "fixture"}}}
            bundle.json_file(path, bom)
            bundle.validate_sbom(path)
            del bom["metadata"]["component"]["name"]
            bundle.json_file(path, bom)
            with self.assertRaises(subprocess.CalledProcessError) as error:
                bundle.validate_sbom(path)
            self.assertEqual(error.exception.returncode, 1)


if __name__ == "__main__":
    unittest.main()
