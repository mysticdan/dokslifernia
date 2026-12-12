#!/usr/bin/env bash
set -euo pipefail

if [[ "$ATTEST_RESULT" != success ]]; then
  printf 'BLOCKED: attestation job result %s\n' "$ATTEST_RESULT" >&2
  exit 1
fi

cd "$RUNNER_TEMP/candidate"
archive=dokslifernia-linux-x86_64.tar.gz
for subject in "$archive" benchmark; do
  printf 'Verifying provenance for %s\n' "$subject"
  gh attestation verify "$subject" --repo "$GITHUB_REPOSITORY" \
    --signer-workflow "$GITHUB_REPOSITORY/.github/workflows/release-candidate.yml" \
    --source-ref "$GITHUB_REF" --source-digest "$GITHUB_SHA" --deny-self-hosted-runners
done

if [[ "$(sha256sum "$archive")" != "$(cat SHA256SUMS)" ]]; then
  printf 'Archive checksum mismatch\n' >&2
  exit 1
fi
mkdir "$RUNNER_TEMP/installed"
tar -xzf "$archive" -C "$RUNNER_TEMP/installed"
cd "$RUNNER_TEMP/installed/dokslifernia"
python3 - <<'PY' | sha256sum --strict -c
import json
import os

with open("manifest.json") as file:
    manifest = json.load(file)
if manifest["source_sha"] != os.environ["GITHUB_SHA"]:
    raise SystemExit("unexpected candidate source SHA")
for name in ("dokslifernia-parser", "dokslifernia-server", "dokslifernia-worker"):
    print(f"{manifest['binary_sha256'][name]}  bin/{name}")
PY
chmod 755 "$RUNNER_TEMP/candidate/benchmark"
