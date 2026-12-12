# Dokslifernia candidate install

Use a clean x86-64 Ubuntu 24.04 host with a supported Linux kernel (5.9 or
newer), seccomp filter loading, `close_range`, and PostgreSQL 16 or later
with its `psql` client.
The native binaries use the host's GNU C runtime. The SBOMs list the versions
on the build runner. Rust, Docker and Chrome are only needed for building or
running the corresponding verification tools.

Download the artifact from the candidate's GitHub Actions run and set
`CANDIDATE_SHA` to the full expected development commit. From the downloaded
artifact directory, use a recent GitHub CLI with attestation support.

```sh
(
  set -eu
  archive=dokslifernia-linux-x86_64.tar.gz
  gh attestation verify "$archive" \
    --repo mysticdan/dokslifernia \
    --signer-workflow mysticdan/dokslifernia/.github/workflows/release-candidate.yml \
    --source-ref refs/heads/feat/dokslifernia-mvp \
    --source-digest "${CANDIDATE_SHA:?set the full candidate SHA}" \
    --deny-self-hosted-runners
  test "$(sha256sum "$archive")" = "$(cat SHA256SUMS)"
  mkdir candidate-install
  tar -xzf "$archive" -C candidate-install
  cat candidate-install/dokslifernia/manifest.json
)
```

Continue only after the command succeeds. Confirm that `manifest.json` names
the expected source SHA. It records the
version, target, compiler, lockfile digest and the three binary digests.
The archive also has `LICENSE`, `THIRD-PARTY-NOTICES.md`, `licenses/`,
`sbom/`, `Cargo.lock` and `deploy/runtime-grants.sql`.

Keep the three executables together under `bin/` in a directory writable
only by the installer. Run migrations with the PostgreSQL maintenance URL,
then apply the included grants after creating a restricted runtime login.

```sh
cd candidate-install/dokslifernia
bin/dokslifernia-server migrate
psql "$DATABASE_URL" -X -v ON_ERROR_STOP=1 -v app_role="$RUNTIME_ROLE" -f deploy/runtime-grants.sql
bin/dokslifernia-server create-account analyst operator 0
bin/dokslifernia-server create-worker
```

Pass the initial account password on stdin and store the emitted worker
token securely. Start `bin/dokslifernia-server` as an unprivileged user with
the runtime database URL. Start `bin/dokslifernia-worker` under a separate
unprivileged account with `DOKSLIFERNIA_WORKER_TOKEN` and
`DOKSLIFERNIA_INTERNAL_URL=http://127.0.0.1:3000`. The worker needs no database
credential. The server and worker find the sibling parser automatically.
Keep the listener on loopback for this verification.

Check `/health` and `/ready`, sign in as the operator and submit an approved
fixture. The Actions smoke also imports synthetic fixtures with the worker,
checks the restricted role and exercises HTMX and authenticated JSON. Check
the candidate's exact-SHA job outcomes for observed results.

The checksum verifies the archive's bytes. The attestation verifies the
GitHub workflow identity, source revision and subject digest. Independent
builds would need to be compared before claiming byte-for-byte reproducibility.
