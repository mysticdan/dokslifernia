#!/usr/bin/env python3
"""Exercise the production install gate using disposable files and a fake Gh verifier."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest


SCRIPTS = Path(__file__).resolve().parent
ARCHIVE = "dokslifernia-linux-x86_64.tar.gz"
SHA = "a" * 40


class InstallTest(unittest.TestCase):
    def check_install(self, attestation_result="success", rejected_subject="", expected=True):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            candidate = root / "candidate"
            candidate.mkdir()
            benchmark = candidate / "benchmark"
            benchmark.write_text("fixture")
            bundle = root / "dokslifernia"
            (bundle / "bin").mkdir(parents=True)
            digests = {}
            for name in ("dokslifernia-parser", "dokslifernia-server", "dokslifernia-worker"):
                binary = bundle / "bin" / name
                binary.write_text(name)
                digests[name] = hashlib.sha256(binary.read_bytes()).hexdigest()
            (bundle / "manifest.json").write_text(json.dumps({"source_sha": SHA, "binary_sha256": digests}))
            archive = candidate / ARCHIVE
            with tarfile.open(archive, "w:gz") as tar:
                tar.add(bundle, arcname=bundle.name)
            (candidate / "SHA256SUMS").write_text(f"{hashlib.sha256(archive.read_bytes()).hexdigest()}  {ARCHIVE}\n")

            gh = root / "gh"
            gh.write_text('#!/bin/bash\nprintf "verified target: %s\\n" "$3"\n[[ "$3" != "$REJECTED_SUBJECT" ]]\n')
            gh.chmod(0o755)
            evidence = root / "evidence"
            env = dict(os.environ, PATH=f"{root}:{os.environ['PATH']}", RUNNER_TEMP=str(root),
                       VERIFY_EVIDENCE_DIR=str(evidence), ATTEST_RESULT=attestation_result,
                       REJECTED_SUBJECT=rejected_subject, GITHUB_REPOSITORY="fixture/fixture",
                       GITHUB_REF="refs/heads/feat/dokslifernia-mvp", GITHUB_SHA=SHA)
            result = subprocess.run(["bash", SCRIPTS / "release-evidence.sh", "install", "bash",
                                     SCRIPTS / "install-candidate.sh"], env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, int(not expected), result.stdout + result.stderr)
            self.assertEqual((root / "installed").exists(), expected)
            self.assertEqual(bool(benchmark.stat().st_mode & 0o111), expected)
            log = (evidence / "install.log").read_text()
            self.assertIn(f"exit_code: {result.returncode}", log)
            if attestation_result != "success":
                self.assertIn(f"BLOCKED: attestation job result {attestation_result}", log)
                self.assertNotIn("verified target:", log)
            else:
                self.assertIn(f"verified target: {ARCHIVE}", log)
                self.assertEqual("verified target: benchmark" in log, rejected_subject != ARCHIVE)

    def test_installs_only_after_both_subjects_verify(self):
        self.check_install()

    def test_missing_attestation_blocks_install(self):
        self.check_install(attestation_result="failure", expected=False)

    def test_rejected_subject_blocks_install_and_retains_evidence(self):
        for subject in (ARCHIVE, "benchmark"):
            with self.subTest(subject=subject):
                self.check_install(rejected_subject=subject, expected=False)


if __name__ == "__main__":
    unittest.main()
